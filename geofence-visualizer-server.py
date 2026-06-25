from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import math
import os
import platform
import socket
import subprocess
import sys

try:
    from shapely.geometry import Polygon
except ModuleNotFoundError:
    Polygon = None


ROOT = Path(__file__).resolve().parents[1] if Path(__file__).resolve().parent.name == "tools" else Path(__file__).resolve().parent
EARTH_RADIUS = 6378137.0


def ensure_dependencies():
    if Polygon is None:
        raise RuntimeError(
            "缺少依赖 Shapely。请先在工具目录执行：python3 -m pip install -r requirements.txt"
        )


def open_browser(url):
    try:
        system = platform.system()
        if system == "Darwin":
            subprocess.Popen(["open", url])
            return True
        if system == "Windows":
            os.startfile(url)  # type: ignore[attr-defined]
            return True
        subprocess.Popen(["xdg-open", url])
        return True
    except Exception as exc:
        print(f"自动打开浏览器失败：{exc}")
        print(f"请手动复制地址访问：{url}")
        return False


def parse_coords(text):
    raw = str(text or "").strip()
    if not raw:
        raise ValueError("请输入 WKT 或坐标串。")

    body = raw
    upper = raw.upper()
    if upper.startswith("POLYGON"):
        start = raw.find("((")
        end = raw.rfind("))")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("WKT POLYGON 格式不正确。")
        body = raw[start + 2 : end]
    elif upper.startswith("MULTIPOLYGON"):
        start = raw.find("(((")
        end = raw.find(")))", start)
        if start == -1 or end == -1:
            raise ValueError("WKT MULTIPOLYGON 格式不正确。")
        body = raw[start + 3 : end]

    parts = []
    if ";" in body:
        parts = [item.strip() for item in body.replace("\n", ";").replace("\r", ";").split(";")]
    else:
        parts = [item.strip() for item in body.replace("\n", ",").replace("\r", ",").split(",")]

    coords = []
    for item in parts:
        if not item:
            continue
        nums = [part for part in item.replace(",", " ").split() if part]
        if len(nums) < 2:
            raise ValueError(f"无法识别坐标：{item}")
        coords.append((float(nums[0]), float(nums[1])))

    if len(coords) < 4:
        raise ValueError("围栏至少需要 4 个点。")
    if not same_point(coords[0], coords[-1]):
        coords.append(coords[0])
    return coords


def same_point(a, b):
    return abs(a[0] - b[0]) < 1e-10 and abs(a[1] - b[1]) < 1e-10


def normalize_ring(coords):
    return coords[:-1] if coords and same_point(coords[0], coords[-1]) else list(coords)


def triangle_area(a, b, c):
    return abs((a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1])) / 2)


def simplify_covering(points, target_unique, source_geom):
    if len(points) <= target_unique:
        return list(points)

    current = list(points)
    while len(current) > target_unique:
        candidates = sorted(
            (
                (
                    triangle_area(
                        current[(i - 1) % len(current)],
                        current[i],
                        current[(i + 1) % len(current)],
                    ),
                    i,
                )
                for i in range(len(current))
            ),
            key=lambda item: item[0],
        )

        removed = False
        for _, idx in candidates:
            candidate = current[:idx] + current[idx + 1 :]
            if len(candidate) < 4:
                continue
            poly = Polygon(candidate)
            if poly.is_valid and poly.covers(source_geom):
                current = candidate
                removed = True
                break
        if not removed:
            break
    return current


def best_buffer_polygon(source_poly, buffer_meters):
    buffered = source_poly.buffer(buffer_meters, resolution=1, join_style="mitre", mitre_limit=2.0)
    if buffered.geom_type == "MultiPolygon":
        buffered = max(buffered.geoms, key=lambda geom: geom.area)
    if not buffered.is_valid:
        buffered = buffered.buffer(0)
    if buffered.geom_type == "MultiPolygon":
        buffered = max(buffered.geoms, key=lambda geom: geom.area)
    return buffered


def process_geofence(text, target_points, buffer_meters):
    ensure_dependencies()
    source = parse_coords(text)
    ring_ll = normalize_ring(source)
    target_points = int(target_points)
    buffer_meters = float(buffer_meters)

    if target_points < 4:
        raise ValueError("目标点数必须是大于等于 4 的整数。")
    if target_points >= len(source):
        raise ValueError(
            f"坐标串已识别，共 {len(source)} 点（其中有效轮廓点 {len(ring_ll)} 个，最后 1 点为闭合重复点）。"
            f"目标点数必须小于原始点数量，请输入 {len(source) - 1} 或更小的数值。"
        )
    if buffer_meters < 0:
        raise ValueError("外扩距离必须是大于等于 0 的数字。")

    lat0 = sum(lat for _, lat in ring_ll) / len(ring_ll)
    lon0 = sum(lon for lon, _ in ring_ll) / len(ring_ll)
    cos0 = math.cos(math.radians(lat0))

    def project(point):
        lon, lat = point
        return (
            math.radians(lon - lon0) * EARTH_RADIUS * cos0,
            math.radians(lat - lat0) * EARTH_RADIUS,
        )

    def unproject(point):
        x, y = point
        return (
            lon0 + math.degrees(x / (EARTH_RADIUS * cos0)),
            lat0 + math.degrees(y / EARTH_RADIUS),
        )

    projected = [project(point) for point in ring_ll]
    source_poly = Polygon(projected)
    if not source_poly.is_valid:
        source_poly = source_poly.buffer(0)
    if source_poly.geom_type == "MultiPolygon":
        source_poly = max(source_poly.geoms, key=lambda geom: geom.area)

    target_unique = min(target_points - 1, len(ring_ll))
    buffered = best_buffer_polygon(source_poly, buffer_meters)
    points = list(buffered.exterior.coords[:-1])
    simplified = simplify_covering(points, target_unique, source_poly)
    result_poly = Polygon(simplified)

    if not result_poly.is_valid:
        raise ValueError("抽稀后产生内相交。")
    if not result_poly.covers(source_poly):
        raise ValueError("抽稀后未覆盖原始轮廓。")

    output = [unproject(point) for point in simplified]
    output.append(output[0])
    return {
        "source": [{"lon": lon, "lat": lat} for lon, lat in source],
        "output": [{"lon": lon, "lat": lat} for lon, lat in output],
        "mode": "Excel同款精确算法：Shapely缓冲保覆盖抽稀",
        "checks": {
            "closed": same_point(output[0], output[-1]),
            "valid": result_poly.is_valid,
            "covers": result_poly.covers(source_poly),
        },
        "targetTotal": target_points,
        "buffer": buffer_meters,
        "areaDelta": ((result_poly.area / max(source_poly.area, 1)) - 1) * 100,
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        if self.path != "/api/simplify":
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            result = process_geofence(
                payload.get("text", ""),
                payload.get("targetPoints", 99),
                payload.get("bufferMeters", 20),
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode("utf-8"))
        except Exception as exc:
            self.send_response(400)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8"))


def main():
    try:
        ensure_dependencies()
    except RuntimeError as exc:
        print("")
        print(str(exc))
        print("")
        print("Windows 可尝试：py -3 -m pip install -r requirements.txt")
        print("macOS 可尝试：python3 -m pip install -r requirements.txt")
        raise SystemExit(1)

    server = None
    port = None
    for candidate in range(8765, 8786):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
            port = candidate
            break
        except OSError as exc:
            if exc.errno not in (48, 98, 10048):
                raise

    if server is None or port is None:
        print("8765-8785 端口都被占用，请关闭旧的工具窗口后重试。")
        raise SystemExit(1)

    url = f"http://127.0.0.1:{port}/geofence-visualizer.html"
    print(f"Geofence visualizer server: {url}")
    open_browser(url)
    server.serve_forever()


if __name__ == "__main__":
    main()
