"""Render both AppKit appearance variants with the same paths, fonts and readings as the widget."""

from pathlib import Path as File
import Quartz  # noqa: F401 - register Core Graphics types before creating the bitmap


from drawing import (
    DETAIL,
    REFRESH_FRAME,
    A,
    H,
    Rect,
    W,
    color,
    draw,
    fill,
    refresh_icon,
    rgb,
    sample,
)

app = A.NSApplication.sharedApplication()
app.setActivationPolicy_(A.NSApplicationActivationPolicyAccessory)


def paint(size, func, path, scale=2):
    w, h = size
    img = A.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, w * scale, h * scale, 8, 4, True, False, A.NSCalibratedRGBColorSpace, 0, 0
    )
    img.setSize_(size)
    ctx = A.NSGraphicsContext.graphicsContextWithBitmapImageRep_(img)
    A.NSGraphicsContext.saveGraphicsState()
    A.NSGraphicsContext.setCurrentContext_(ctx)
    xf = A.NSAffineTransform.transform()
    xf.translateXBy_yBy_(0, h)
    xf.scaleXBy_yBy_(1, -1)
    xf.concat()
    flip = A.NSGraphicsContext.graphicsContextWithCGContext_flipped_(ctx.CGContext(), True)
    A.NSGraphicsContext.setCurrentContext_(flip)
    func(w, h)
    A.NSGraphicsContext.restoreGraphicsState()
    path.write_bytes(bytes(img.representationUsingType_properties_(A.NSBitmapImageFileTypePNG, {})))


def pair(w, h):
    data = sample()
    grad = A.NSGradient.alloc().initWithStartingColor_endingColor_(rgb("BFDBEB"), rgb("445B7B"))
    grad.drawInRect_angle_(Rect(0, 0, w, h), 75)
    for n, theme in enumerate((False, True)):
        A.NSGraphicsContext.saveGraphicsState()
        tr = A.NSAffineTransform.transform()
        tr.translateXBy_yBy_(24, 24 + n * (H + 18))
        tr.concat()
        shadow = A.NSShadow.new()
        shadow.setShadowColor_(color(0.02, 0.24))
        shadow.setShadowBlurRadius_(15)
        shadow.setShadowOffset_((0, -4))
        A.NSGraphicsContext.saveGraphicsState()
        shadow.set()
        fill((0, 0, W, H), 26, rgb("19202A", 0.92) if theme else rgb("F8F9FB", 0.92))
        A.NSGraphicsContext.restoreGraphicsState()
        draw(data, theme, demo=True)
        refresh_icon(REFRESH_FRAME[0] + 16, REFRESH_FRAME[1] + 16, theme)
        A.NSGraphicsContext.restoreGraphicsState()


def ic(w, h):
    fill((46, 46, 420, 420), 97, rgb("17302B"))
    for x, y, v in ((172, 172, 0.74), (340, 172, 0.5), (172, 340, 0.87), (340, 340, 0.98)):
        for f, c in ((1, rgb("39574E")), (v, rgb("4CEE85"))):
            p = A.NSBezierPath.bezierPath()
            p.appendBezierPathWithArcWithCenter_radius_startAngle_endAngle_clockwise_(
                (x, y), 61, -90, -90 + f * 360, False
            )
            p.setLineWidth_(19)
            p.setLineCapStyle_(A.NSRoundLineCapStyle)
            c.setStroke()
            p.stroke()


if __name__ == "__main__":
    paint((W + 48, H * 2 + 66), pair, File("preview.png"))
    paint(
        (W, DETAIL),
        lambda w, h: (fill((0, 0, w, h), 24, rgb("202328")), draw(sample(), True, True, demo=True)),
        File("detail.png"),
    )
    paint((512, 512), ic, File("icon.png"))
