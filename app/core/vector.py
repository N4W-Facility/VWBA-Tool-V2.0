"""Reading the shapefiles of a project (points, lines and polygons), only to draw them."""
import struct
from itertools import pairwise
from pathlib import Path

import numpy as np

_POINT, _LINE, _POLYGON = 1, 3, 5


def read_shapes(path, bbox=None) -> list:
    """One list of parts [[x, y], ...] for each shape of a .shp file.

    bbox -- (west, south, east, north): lines and polygons outside it are skipped.
    """
    shapes = []
    with open(Path(path), "rb") as stream:
        stream.seek(100)
        while head := stream.read(8):
            body = stream.read(struct.unpack(">ii", head)[1] * 2)
            kind = struct.unpack("<i", body[:4])[0]
            if kind == _POINT:
                shapes.append([[list(struct.unpack("<2d", body[4:20]))]])
                continue
            if kind not in (_LINE, _POLYGON):
                continue
            west, south, east, north = struct.unpack("<4d", body[4:36])
            if bbox and (east < bbox[0] or west > bbox[2] or north < bbox[1] or south > bbox[3]):
                continue
            n_parts, n_points = struct.unpack("<ii", body[36:44])
            starts = [*struct.unpack(f"<{n_parts}i", body[44:44 + 4 * n_parts]), n_points]
            points = np.frombuffer(body, "<f8", 2 * n_points, 44 + 4 * n_parts).reshape(-1, 2)
            shapes.append([np.round(points[a:b], 6).tolist() for a, b in pairwise(starts)])
    return shapes
