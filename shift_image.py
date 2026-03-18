from PIL import Image


def shift_image(image, xstep, ystep):
    # AFFINE transform (ax+by+c,ex+dy+f)
    a = 1
    b = 0
    c = xstep  # xshift
    d = 0
    e = 1
    f = ystep  # yshift
    return image.transform(image.size, Image.AFFINE, (a, b, c, d, e, f))  # pylint: disable=no-member
