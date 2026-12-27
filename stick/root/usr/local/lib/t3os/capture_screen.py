"""Captures the X11 root window as a lossless PNG on stdout. desktop_mcp.py runs it for screenshots.

Reading the root window through libX11 and encoding directly with libpng avoids ImageMagick's
16-bit pixel conversion, color-counting pass, and OpenMP thread pool. Xlib exits the process if
the screen goes away, so this runs in a process of its own. Falls back to ImageMagick's `import`
if libX11, libpng16, or a 32-bit little-endian BGRX visual is unavailable.
"""

import ctypes
import os
import sys

IMPORT_CMD = ["import", "-window", "root", "-define", "png:compression-level=1", "png:-"]
ZPIXMAP = 2
PNG_COLOR_TYPE_RGB = 2
PNG_FILTER_SUB = 0x10
PNG_FILLER_AFTER = 1


class XImage(ctypes.Structure):
    _fields_ = [
        ("width", ctypes.c_int), ("height", ctypes.c_int),
        ("xoffset", ctypes.c_int), ("format", ctypes.c_int),
        ("data", ctypes.c_void_p), ("byte_order", ctypes.c_int),
        ("bitmap_unit", ctypes.c_int), ("bitmap_bit_order", ctypes.c_int),
        ("bitmap_pad", ctypes.c_int), ("depth", ctypes.c_int),
        ("bytes_per_line", ctypes.c_int), ("bits_per_pixel", ctypes.c_int),
        ("red_mask", ctypes.c_ulong), ("green_mask", ctypes.c_ulong), ("blue_mask", ctypes.c_ulong),
    ]


class XWindowAttributes(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_int), ("y", ctypes.c_int),
        ("width", ctypes.c_int), ("height", ctypes.c_int),
        ("border_width", ctypes.c_int), ("depth", ctypes.c_int),
        ("visual", ctypes.c_void_p), ("root", ctypes.c_ulong),
        ("_pad", ctypes.c_byte * 128),  # covers the remaining fields of XWindowAttributes on LP64
    ]


def is_bgrx32(im: XImage, width: int) -> bool:
    return (
        im.bits_per_pixel == 32
        and im.byte_order == 0
        and im.red_mask == 0xFF0000
        and im.green_mask == 0x00FF00
        and im.blue_mask == 0x0000FF
        and im.bytes_per_line >= width * 4
    )


def fallback() -> None:
    os.execvp(IMPORT_CMD[0], IMPORT_CMD)


def capture() -> None:
    try:
        x11 = ctypes.CDLL("libX11.so.6")
        png = ctypes.CDLL("libpng16.so.16")
        libc = ctypes.CDLL("libc.so.6")
    except OSError:
        fallback()

    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XDefaultRootWindow.restype = ctypes.c_ulong
    x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    x11.XGetWindowAttributes.restype = ctypes.c_int
    x11.XGetWindowAttributes.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(XWindowAttributes)]
    x11.XGetImage.restype = ctypes.POINTER(XImage)
    x11.XGetImage.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                              ctypes.c_uint, ctypes.c_uint, ctypes.c_ulong, ctypes.c_int]
    x11.XDestroyImage.argtypes = [ctypes.POINTER(XImage)]
    x11.XCloseDisplay.argtypes = [ctypes.c_void_p]

    libc.fdopen.restype = ctypes.c_void_p
    libc.fdopen.argtypes = [ctypes.c_int, ctypes.c_char_p]
    libc.fflush.restype = ctypes.c_int
    libc.fflush.argtypes = [ctypes.c_void_p]

    png.png_get_libpng_ver.restype = ctypes.c_char_p
    png.png_get_libpng_ver.argtypes = [ctypes.c_void_p]
    png.png_create_write_struct.restype = ctypes.c_void_p
    png.png_create_write_struct.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    png.png_create_info_struct.restype = ctypes.c_void_p
    png.png_create_info_struct.argtypes = [ctypes.c_void_p]
    png.png_init_io.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    png.png_set_IHDR.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32,
                                 ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    png.png_set_compression_level.argtypes = [ctypes.c_void_p, ctypes.c_int]
    png.png_set_filter.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
    png.png_write_info.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    png.png_set_bgr.argtypes = [ctypes.c_void_p]
    png.png_set_filler.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int]
    png.png_write_image.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    png.png_write_end.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    png.png_destroy_write_struct.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p)]

    dpy = x11.XOpenDisplay(None)
    if not dpy:
        sys.exit("cannot open the screen to capture a screenshot")
    img_p = None
    try:
        root = x11.XDefaultRootWindow(dpy)
        attr = XWindowAttributes()
        if not x11.XGetWindowAttributes(dpy, root, ctypes.byref(attr)) or attr.width <= 0 or attr.height <= 0:
            x11.XCloseDisplay(dpy)
            dpy = None
            fallback()
        w, h = attr.width, attr.height
        img_p = x11.XGetImage(dpy, root, 0, 0, w, h, 0xFFFFFFFF, ZPIXMAP)
        if not img_p or not is_bgrx32(img_p.contents, w):
            if img_p:
                x11.XDestroyImage(img_p)
                img_p = None
            x11.XCloseDisplay(dpy)
            dpy = None
            fallback()
        im = img_p.contents
        fp = libc.fdopen(1, b"wb")
        if not fp:
            sys.exit("cannot open stdout for screenshot")
        pp = ctypes.c_void_p(png.png_create_write_struct(png.png_get_libpng_ver(None), None, None, None))
        ip = ctypes.c_void_p(png.png_create_info_struct(pp)) if pp.value else ctypes.c_void_p()
        if not pp.value or not ip.value:
            if pp.value:
                png.png_destroy_write_struct(ctypes.byref(pp), ctypes.byref(ip))
            x11.XDestroyImage(img_p)
            img_p = None
            x11.XCloseDisplay(dpy)
            dpy = None
            fallback()
        try:
            png.png_init_io(pp, fp)
            png.png_set_IHDR(pp, ip, w, h, 8, PNG_COLOR_TYPE_RGB, 0, 0, 0)
            png.png_set_compression_level(pp, 1)
            png.png_set_filter(pp, 0, PNG_FILTER_SUB)
            png.png_write_info(pp, ip)
            png.png_set_bgr(pp)
            png.png_set_filler(pp, 0, PNG_FILLER_AFTER)
            rows = (ctypes.c_void_p * h)(*(im.data + y * im.bytes_per_line for y in range(h)))
            png.png_write_image(pp, rows)
            png.png_write_end(pp, None)
            if libc.fflush(fp) != 0:
                sys.exit("failed to write screenshot")
        finally:
            png.png_destroy_write_struct(ctypes.byref(pp), ctypes.byref(ip))
    finally:
        if img_p:
            x11.XDestroyImage(img_p)
        if dpy:
            x11.XCloseDisplay(dpy)


if __name__ == "__main__":
    capture()
