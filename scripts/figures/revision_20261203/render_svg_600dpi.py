#!/usr/bin/env python3
"""Render an SVG to a white-background 600 dpi LZW TIFF via system librsvg/Cairo."""

from __future__ import annotations

import argparse
import ctypes
from pathlib import Path

from PIL import Image


class Rectangle(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double),
                ("width", ctypes.c_double), ("height", ctypes.c_double)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("svg", type=Path)
    parser.add_argument("tiff", type=Path)
    parser.add_argument("--width", type=int, required=True)
    parser.add_argument("--height", type=int, required=True)
    args = parser.parse_args()

    rsvg = ctypes.CDLL("librsvg-2.so.2")
    cairo = ctypes.CDLL("libcairo.so.2")
    gobject = ctypes.CDLL("libgobject-2.0.so.0")

    rsvg.rsvg_handle_new_from_file.argtypes = [ctypes.c_char_p, ctypes.POINTER(ctypes.c_void_p)]
    rsvg.rsvg_handle_new_from_file.restype = ctypes.c_void_p
    rsvg.rsvg_handle_render_document.argtypes = [
        ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(Rectangle),
        ctypes.POINTER(ctypes.c_void_p),
    ]
    rsvg.rsvg_handle_render_document.restype = ctypes.c_int
    cairo.cairo_image_surface_create.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
    cairo.cairo_image_surface_create.restype = ctypes.c_void_p
    cairo.cairo_create.argtypes = [ctypes.c_void_p]
    cairo.cairo_create.restype = ctypes.c_void_p
    cairo.cairo_set_source_rgb.argtypes = [ctypes.c_void_p, ctypes.c_double,
                                           ctypes.c_double, ctypes.c_double]
    cairo.cairo_paint.argtypes = [ctypes.c_void_p]
    cairo.cairo_surface_write_to_png.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    cairo.cairo_surface_write_to_png.restype = ctypes.c_int
    cairo.cairo_destroy.argtypes = [ctypes.c_void_p]
    cairo.cairo_surface_destroy.argtypes = [ctypes.c_void_p]
    gobject.g_object_unref.argtypes = [ctypes.c_void_p]

    error = ctypes.c_void_p()
    handle = rsvg.rsvg_handle_new_from_file(str(args.svg).encode(), ctypes.byref(error))
    if not handle:
        raise RuntimeError("librsvg could not open the SVG")
    surface = cairo.cairo_image_surface_create(0, args.width, args.height)  # ARGB32
    context = cairo.cairo_create(surface)
    cairo.cairo_set_source_rgb(context, 1.0, 1.0, 1.0)
    cairo.cairo_paint(context)
    viewport = Rectangle(0.0, 0.0, float(args.width), float(args.height))
    if not rsvg.rsvg_handle_render_document(handle, context, ctypes.byref(viewport), ctypes.byref(error)):
        raise RuntimeError("librsvg failed while rendering the SVG")

    png = args.tiff.with_suffix(".png")
    if cairo.cairo_surface_write_to_png(surface, str(png).encode()) != 0:
        raise RuntimeError("Cairo failed while writing the PNG")
    cairo.cairo_destroy(context)
    cairo.cairo_surface_destroy(surface)
    gobject.g_object_unref(handle)

    with Image.open(png) as image:
        image.convert("RGB").save(args.tiff, compression="tiff_lzw", dpi=(600, 600))
    with Image.open(args.tiff) as image:
        if image.size != (args.width, args.height):
            raise RuntimeError(f"Unexpected TIFF dimensions: {image.size}")
        if min(image.info.get("dpi", (0, 0))) < 599:
            raise RuntimeError(f"Unexpected TIFF DPI: {image.info.get('dpi')}")
        if image.info.get("compression") != "tiff_lzw":
            raise RuntimeError(f"Unexpected TIFF compression: {image.info.get('compression')}")
    print("PASS", args.tiff, (args.width, args.height), "600 dpi", "tiff_lzw")


if __name__ == "__main__":
    main()
