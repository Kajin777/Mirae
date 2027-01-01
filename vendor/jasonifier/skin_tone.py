"""Shared stock head/body sRGB skin tone transform. No asset data."""
import math
import numpy as np

RANGES = {"hue":(-45,45), "sat":(-50,50), "light":(-25,25)}

def settings(cfg):
    raw=cfg.get('body_skin',{})
    vals=tuple(float(raw.get(k,0)) for k in RANGES)
    if not all(math.isfinite(v) and lo<=v<=hi for v,(lo,hi) in zip(vals,RANGES.values())):
        raise ValueError('Body skin tone outside supported HSL range')
    return vals

def hsl(rgb,hue,sat,light):
    # sRGB HSL: hue in degrees, saturation relative %, lightness additive points.
    r,g,b=np.moveaxis(rgb,-1,0); mx=rgb.max(-1); mn=rgb.min(-1); delta=mx-mn; l=(mx+mn)/2
    s=np.divide(delta,1-np.abs(2*l-1),out=np.zeros_like(l),where=(delta>0)&(l>0)&(l<1))
    dh=np.where(delta>0,delta,1); h=np.where(mx==r,(g-b)/dh,np.where(mx==g,(b-r)/dh+2,(r-g)/dh+4))/6
    h=(h+hue/360)%1; s=np.clip(s*(1+sat/100),0,1); l=np.clip(l+light/100,0,1)
    a=s*np.minimum(l,1-l)
    return np.stack([l-a*np.maximum(-1,np.minimum(np.minimum((h*12+k)%12-3,9-(h*12+k)%12),1)) for k in (0,8,4)],axis=-1)


def tint_stock_head(rgb,cfg):
    vals=settings(cfg)
    if vals==(0,0,0):return rgb.copy()
    out=rgb.copy()
    out[...,:3]=np.rint(np.clip(hsl(rgb[...,:3].astype(np.float32)/255,*vals),0,1)*255).astype(np.uint8)
    return out
