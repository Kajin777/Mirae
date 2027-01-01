"""Jasonifier body HSL beta. No game assets embedded; stock captures extracted locally.
Changes only RGB endpoint fields; BCPack tails left stock unless --include-tail is explicit.
Close game and Jasonifier before apply/restore. Do not distribute capture ZIPs.
"""
import argparse,hashlib,struct,zlib,zipfile,os,io,json,math,subprocess,csv
from pathlib import Path
import numpy as np
from PIL import Image
GAME=None  # The CLI requires an explicit game path; the editor supplies its own.
TARGETS = [{'label': 'lucia_lower_diffuse', 'rel': 'data/ttdb/peds/ttdb_peds_0_3.ttpf', 'size': 953116416, 'dds': 'dds/684784bdaaf9dd3c.dds', 'dds_sha': '473699230ea88bbe5d8ae796c7f7ab977aa41738de661db0bf316911baba16f1', 'chunks': [{'index': 9352, 'physical': 390712064, 'virtual': 923164672, 'pad': 59, 'header': 'cb49179c19dcb003', 'flags': 28, 'slot': 8704, 'virtual_span': 12288, 'next_header': 'ed49175c1adc700a', 'member': 'chunks/ttdb_peds_0_3/9352.bin', 'sha256': '552a70f02546aeb060da5a6bad917f59379a93b957142cbf8e39293d2d15f2c9', 'codec': 'not_zlib'}, {'index': 9353, 'physical': 390720768, 'virtual': 923176960, 'pad': 167, 'header': 'ed49175c1adc700a', 'flags': 28, 'slot': 24576, 'virtual_span': 32768, 'next_header': '4d4a17601cdcc00a', 'member': 'chunks/ttdb_peds_0_3/9353.bin', 'sha256': '730e02ed7fad4abfd84f7f4c59010b309af88bfb61ffb1850450d9a7f3365ba4', 'codec': 'not_zlib'}, {'index': 9354, 'physical': 390745344, 'virtual': 923209728, 'pad': 172, 'header': '4d4a17601cdcc00a', 'flags': 32, 'slot': 93440, 'virtual_span': 131072, 'next_header': 'ba4b176024dcd009', 'member': 'chunks/ttdb_peds_0_3/9354.bin', 'sha256': 'a7488fd119816b750c2e257dc537d2595d5c36a7f0bee84774951b0e5a5aec40', 'codec': 'zlib', 'raw_sha256': '7496b853576e019b1b051da3470a6bb5aaf741afe338bd0c3f01a8f1bc99e58e'}, {'index': 9355, 'physical': 390838784, 'virtual': 923340800, 'pad': 157, 'header': 'ba4b176024dcd009', 'flags': 32, 'slot': 356096, 'virtual_span': 524288, 'next_header': '2951176044dc100d', 'member': 'chunks/ttdb_peds_0_3/9355.bin', 'sha256': 'cfb765fae4806344fd6bbeb73becebc4cca74adf4a5abde0a14fd30468ec2fea', 'codec': 'zlib', 'raw_sha256': 'aa065606e395e8fa27edaa59e8e0ff2973681f3b37e62344a463f3fd5e480a5c'}]}, {'label': 'jason_lower_diffuse', 'rel': 'data/ttdb/peds/ttdb_peds_0_3.ttpf', 'size': 953116416, 'dds': 'dds/c1ea3112fbc3488c.dds', 'dds_sha': 'e036c0ab67cc138b0d8bfb2f3ff5d08cd22ac229011ee751d32f29ee58b1cfb7', 'chunks': [{'index': 17115, 'physical': 730137856, 'virtual': 1721630720, 'pad': 73, 'header': '05852b1c789a9104', 'flags': 28, 'slot': 8960, 'virtual_span': 12288, 'next_header': '28852bdc789ab109', 'member': 'chunks/ttdb_peds_0_3/17115.bin', 'sha256': '8ae83038e04a9ccad341625ee5e186dcfb9df76d2d1dd377ac42c6965769a8cd', 'codec': 'not_zlib'}, {'index': 17116, 'physical': 730146816, 'virtual': 1721643008, 'pad': 155, 'header': '28852bdc789ab109', 'flags': 28, 'slot': 25344, 'virtual_span': 32768, 'next_header': '8b852bdc7a9ae105', 'member': 'chunks/ttdb_peds_0_3/17116.bin', 'sha256': '7a8490d4ef465a9d1945311a077966b7d5a549e6da5f0f5892004da37863b5b6', 'codec': 'not_zlib'}, {'index': 17117, 'physical': 730172160, 'virtual': 1721675776, 'pad': 94, 'header': '8b852bdc7a9ae105', 'flags': 28, 'slot': 98560, 'virtual_span': 131072, 'next_header': '0c872bdc829a8106', 'member': 'chunks/ttdb_peds_0_3/17117.bin', 'sha256': '4f25cbbfa1cd61cf4a9648beb68d8b2805a7226af77d87cf6641ce6e95f24d8f', 'codec': 'not_zlib'}, {'index': 17118, 'physical': 730270720, 'virtual': 1721806848, 'pad': 104, 'header': '0c872bdc829a8106', 'flags': 28, 'slot': 388096, 'virtual_span': 524288, 'next_header': 'f88c2be0a29ab108', 'member': 'chunks/ttdb_peds_0_3/17118.bin', 'sha256': 'e410595c48795d257f5c82d4aa590094e257e9f638d4856d5b6a43cbba533c12', 'codec': 'not_zlib'}]}, {'label': 'lucia_upper_alt_diffuse', 'rel': 'data/ttdb/peds/ttdb_peds_1_3.ttpf', 'size': 965556736, 'dds': 'dds/61210a63220f6879.dds', 'dds_sha': 'd66d5e3e71c2f0aa5a29ff254395c14186f340e0afccc9bbfaccc1fd47591210', 'chunks': [{'index': 8408, 'physical': 359024384, 'virtual': 859746304, 'pad': 209, 'header': '476615dcfacc100d', 'flags': 28, 'slot': 8704, 'virtual_span': 12288, 'next_header': '6966159cfbcce00f', 'member': 'chunks/ttdb_peds_1_3/8408.bin', 'sha256': 'a4015048c91e7a956349347ed57f4fc224ce6b626a190aa34ba4d3f3fde9f420', 'codec': 'not_zlib'}, {'index': 8409, 'physical': 359033088, 'virtual': 859758592, 'pad': 254, 'header': '6966159cfbcce00f', 'flags': 28, 'slot': 24320, 'virtual_span': 32768, 'next_header': 'c86615a0fdcc8016', 'member': 'chunks/ttdb_peds_1_3/8409.bin', 'sha256': '7101dc6540cae3c13f64cc13d760b7eecd54f4173d480993ebbd2d98e32af8b5', 'codec': 'not_zlib'}, {'index': 8410, 'physical': 359057408, 'virtual': 859791360, 'pad': 360, 'header': 'c86615a0fdcc8016', 'flags': 32, 'slot': 92160, 'virtual_span': 131072, 'next_header': '306815a005cdc00c', 'member': 'chunks/ttdb_peds_1_3/8410.bin', 'sha256': '9e65c1e577753cd36129512547d34e0b6573c8deef7e85ba83bb2dba1242edb7', 'codec': 'zlib', 'raw_sha256': '929381a233f3e5c304c21782ffe64c3456092e6ad43626d552b3b6ea4f43b3c8'}, {'index': 8411, 'physical': 359149568, 'virtual': 859922432, 'pad': 204, 'header': '306815a005cdc00c', 'flags': 32, 'slot': 347392, 'virtual_span': 524288, 'next_header': '7d6d15a025cd9000', 'member': 'chunks/ttdb_peds_1_3/8411.bin', 'sha256': 'd5bd50c87f8c0ff40e99684fe7e75f3a05fa2b3fd54c451c9aaba6e6aa2bf57e', 'codec': 'zlib', 'raw_sha256': '94ff77eba1f87d38749d67116e53d744ca529d82db9f3bd0fa345713712c6c88'}]}, {'label': 'lucia_upper_diffuse', 'rel': 'data/ttdb/peds/ttdb_peds_1_3.ttpf', 'size': 965556736, 'dds': 'dds/96f2c7a594e9a3e5.dds', 'dds_sha': 'df4f2259b10932ae359c34408b0f10919f5ff5947fbfb495d4b1dc91b4abcafc', 'chunks': [{'index': 12930, 'physical': 564743424, 'virtual': 1333592064, 'pad': 26, 'header': '4da9211cf43da101', 'flags': 28, 'slot': 8448, 'virtual_span': 12288, 'next_header': '6ea921dcf43d910a', 'member': 'chunks/ttdb_peds_1_3/12930.bin', 'sha256': '37bbba48a70ae6f88d6e406b00047265648649881d6510b82334a0cccb12bd47', 'codec': 'not_zlib'}, {'index': 12931, 'physical': 564751872, 'virtual': 1333604352, 'pad': 169, 'header': '6ea921dcf43d910a', 'flags': 28, 'slot': 23808, 'virtual_span': 32768, 'next_header': 'cba921e0f63d81c8', 'member': 'chunks/ttdb_peds_1_3/12931.bin', 'sha256': 'bbeecd50dddec99391492b4483122741ee1bfa58d9a3b0558fc10ab7e0f83f76', 'codec': 'not_zlib'}, {'index': 12932, 'physical': 564775680, 'virtual': 1333637120, 'pad': 3208, 'header': 'cba921e0f63d81c8', 'flags': 32, 'slot': 91392, 'virtual_span': 131072, 'next_header': '30ab21e0fe3da106', 'member': 'chunks/ttdb_peds_1_3/12932.bin', 'sha256': 'cae06944b68080c0aa700dc886222754d7378786b04aa40a6886222182f49a46', 'codec': 'zlib', 'raw_sha256': 'a6b69723ad647d48332f65307ad9574446fd1bb3c54e1027e4b9ddefe1edc110'}, {'index': 12933, 'physical': 564867072, 'virtual': 1333768192, 'pad': 106, 'header': '30ab21e0fe3da106', 'flags': 32, 'slot': 329984, 'virtual_span': 524288, 'next_header': '39b021e01e3e1104', 'member': 'chunks/ttdb_peds_1_3/12933.bin', 'sha256': '30d127c7846fb47b1b2dbdf376a5575804bd9bc342000e40eb2ea2b6f1c654a9', 'codec': 'zlib', 'raw_sha256': '465d18cef7d868713dfc4c3601d042f0cdab932cd2aa432e596aaccf03e1de04'}]}, {'label': 'lucia_lower_alt_diffuse', 'rel': 'data/ttdb/peds/ttdb_peds_3_3.ttpf', 'size': 957291520, 'dds': 'dds/06c4f867d482a5bf.dds', 'dds_sha': 'bbfb1b6463547990d6b8ed967733e675dcb64a0db6c2095a1f4d4d4282df8b1b', 'chunks': [{'index': 488, 'physical': 25250560, 'virtual': 51580928, 'pad': 140, 'header': '4b81015c4c0cc008', 'flags': 28, 'slot': 8704, 'virtual_span': 12288, 'next_header': '6d8101204d0cf005', 'member': 'chunks/ttdb_peds_3_3/488.bin', 'sha256': '3259313c8d8873493eee5adf299b7ec0c928a7f5068b8906ee1f24bf5abfa6af', 'codec': 'not_zlib'}, {'index': 489, 'physical': 25259264, 'virtual': 51593216, 'pad': 95, 'header': '6d8101204d0cf005', 'flags': 32, 'slot': 23808, 'virtual_span': 32768, 'next_header': 'ca8101204f0c302c', 'member': 'chunks/ttdb_peds_3_3/489.bin', 'sha256': '63c457014529aa8f02f6ca34ab7ad7d702e20930dd36e45f22ba22d0a5eb24d4', 'codec': 'zlib', 'raw_sha256': 'ec218c850665407734fb64cc8e5a4616e0b783e25eb1770f15478fca12b3817f'}, {'index': 490, 'physical': 25283072, 'virtual': 51625984, 'pad': 707, 'header': 'ca8101204f0c302c', 'flags': 32, 'slot': 87552, 'virtual_span': 131072, 'next_header': '20830120570c400d', 'member': 'chunks/ttdb_peds_3_3/490.bin', 'sha256': '55d5759d33051ff721cb353081199343980d831579b1202a480405cebd61c4d0', 'codec': 'zlib', 'raw_sha256': 'b8f4bfd1a7870b7726b0c7efb7783ac62da872a97f9a9285caf95f9900e25b35'}, {'index': 491, 'physical': 25370624, 'virtual': 51757056, 'pad': 212, 'header': '20830120570c400d', 'flags': 32, 'slot': 324608, 'virtual_span': 524288, 'next_header': '14880120770c9000', 'member': 'chunks/ttdb_peds_3_3/491.bin', 'sha256': 'ee3b46e092d2cef73be709505d8a4928c8379750f17af9a72eff6521e8d09402', 'codec': 'zlib', 'raw_sha256': '553956b32ec492f68fb723efb195325b58d6c9f09e779a307c14c66722cee179'}]}, {'label': 'jason_upper_diffuse', 'rel': 'data/ttdb/peds/ttdb_peds_3_3.ttpf', 'size': 957291520, 'dds': 'dds/c17045096fb434eb.dds', 'dds_sha': '7c7dafd8f21365e41ebe33bdc45452a8d64a388b40e24ea1603be690550c3701', 'chunks': [{'index': 16582, 'physical': 714833152, 'virtual': 1660309504, 'pad': 238, 'header': '7d9b2a5cd98be10e', 'flags': 28, 'slot': 8960, 'virtual_span': 12288, 'next_header': 'a09b2a1cda8b810e', 'member': 'chunks/ttdb_peds_3_3/16582.bin', 'sha256': '29e2d460239e13cf527724d9b698a4502598afefa0068157db8d6e4909c046ad', 'codec': 'not_zlib'}, {'index': 16583, 'physical': 714842112, 'virtual': 1660321792, 'pad': 232, 'header': 'a09b2a1cda8b810e', 'flags': 28, 'slot': 25088, 'virtual_span': 32768, 'next_header': '029c2a1cdc8b7103', 'member': 'chunks/ttdb_peds_3_3/16583.bin', 'sha256': '00ca5f1ca0f8971970e81aad7297c639c78922fc1fa30c11221ab5f1635d4fa8', 'codec': 'not_zlib'}, {'index': 16584, 'physical': 714867200, 'virtual': 1660354560, 'pad': 55, 'header': '029c2a1cdc8b7103', 'flags': 28, 'slot': 98304, 'virtual_span': 131072, 'next_header': '829d2a1ce48b5102', 'member': 'chunks/ttdb_peds_3_3/16584.bin', 'sha256': 'c1f926e0817b2138dc1f610151234dade190e20551be55b0488ee4b6c8cfb14b', 'codec': 'not_zlib'}, {'index': 16585, 'physical': 714965504, 'virtual': 1660485632, 'pad': 37, 'header': '829d2a1ce48b5102', 'flags': 28, 'slot': 387072, 'virtual_span': 524288, 'next_header': '6aa32a20048c410d', 'member': 'chunks/ttdb_peds_3_3/16585.bin', 'sha256': '5cfdb125353be3848c49f156a572ba6a7312869100fcb9e521ad04110ff82608', 'codec': 'not_zlib'}]}]

_MICRO = [
    ["x0x1x2x3y0y1y2y3", "--x0x1x2y0y1y2x3", "----x0x1y0y1y2x2", "------x0y0y1x1x2", "--------y0y1x0x1"],
    ["x0x1x2y1y0y2x3y3", "--x0x1x2y0y1y2x3", "----x0x1y0y1x2y2", "------x0y0x1x2y1", "--------x0y0x1y1"],
]

def swizzle_gfx10(lin_bytes, bw, bh, bpb, kind, blk_log2):
    el_log2 = {8: 3, 16: 4}[bpb]
    micro = _MICRO[kind][el_log2]
    axes = [[], []]
    for bit in range(8):
        ch, idx = micro[2 * bit], micro[2 * bit + 1]
        if ch in ('x', 'y'):
            ax = 0 if ch == 'x' else 1
            i = int(idx)
            while len(axes[ax]) <= i:
                axes[ax].append(0)
            axes[ax][i] = bit
    order = [1, 0]
    for k, bit in enumerate(range(8, blk_log2)):
        axes[order[k % 2]].append(bit)
    ax_x, ax_y = axes
    tw, th = 1 << len(ax_x), 1 << len(ax_y)
    pw, ph = max(bw, tw), max(bh, th)
    lut_x = np.zeros(tw, np.int32)
    for c in range(tw):
        v = 0
        for i, to in enumerate(ax_x):
            if (c >> i) & 1:
                v |= (1 << to)
        lut_x[c] = v >> el_log2
    lut_y = np.zeros(th, np.int32)
    for c in range(th):
        v = 0
        for i, to in enumerate(ax_y):
            if (c >> i) & 1:
                v |= (1 << to)
        lut_y[c] = v >> el_log2
    arr = np.frombuffer(lin_bytes, dtype=np.uint8).reshape(bh, bw, bpb)
    ys, xs = np.mgrid[0:bh, 0:bw]
    tx, ty = xs % tw, ys % th
    bx, by = xs // tw, ys // th
    dst = (by * (pw // tw) + bx) * (tw * th) + (lut_x[tx] | lut_y[ty])
    out = np.zeros((ph * pw, bpb), np.uint8)
    out[dst.ravel()] = arr.reshape(-1, bpb)
    return out.tobytes()

FIELDS={0:(5,6,4,0),1:(8,4,6,0),2:(9,6,5,0),3:(10,4,7,0),4:(8,2,5,6),5:(8,2,7,8),6:(7,2,7,7),7:(14,4,5,5)}

def sha(b): return hashlib.sha256(b).hexdigest()

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def read_at(f,o,n):
    f.seek(o);b=f.read(n);require(len(b)==n,'Short read');return b

def rgba(data,header,w,h):
    hd=bytearray(header);struct.pack_into('<II',hd,12,h,w);struct.pack_into('<I',hd,20,len(data));struct.pack_into('<I',hd,28,1)
    return np.asarray(Image.open(io.BytesIO(bytes(hd)+data)).convert('RGBA'))

from skin_tone import hsl, settings

def endpoints(data,hue,sat,light,step=1):
    x=np.frombuffer(data,np.uint8).reshape(-1,16); bits=np.unpackbits(x,axis=1,bitorder='little'); first=x[:,0]
    require(np.all(first!=0),'Invalid BC7 mode')
    for mode,(pos,n,rb,ab) in FIELDS.items():
        ids=np.where((first & ((1<<(mode+1))-1))==(1<<mode))[0]
        if not len(ids):continue
        for rot in (range(4) if mode in (4,5) else (0,)):
            ix=ids[((first[ids]>>(mode+1))&3)==rot] if mode in (4,5) else ids
            if not len(ix):continue
            part=bits[ix].copy(); channels=[3 if rot and c==rot-1 else c for c in range(3)]; hasp=mode in (0,1,3,6,7)
            pstart=pos+n*(3*rb+ab); p=part[:,pstart+np.arange(n)//(2 if mode==1 else 1)] if hasp else np.zeros((len(ix),n),np.uint8)
            old=[]; specs=[]
            for c in channels:
                width=ab if c==3 else rb; start=pos+c*n*rb; idx=start+np.arange(n)[:,None]*width+np.arange(width); q=(part[:,idx]*(1<<np.arange(width))).sum(-1)
                v=(q*2+p) if hasp else q; w=width+int(hasp); rgb=((v<<(8-w))|(v>>(2*w-8)))/255
                old.append(rgb); specs.append((width,idx))
            rgb=np.stack(old,axis=-1); desired=hsl(rgb,hue,sat,light)
            for c,(width,idx) in enumerate(specs):
                q=np.rint((desired[:,:,c]*((1<<(width+int(hasp)))-1)-p)/(2 if hasp else 1)); q=np.clip(np.rint(q/step)*step,0,(1<<width)-1).astype(np.uint8)
                part[:,idx]=(q[:,:,None]>>np.arange(width))&1
            bits[ix]=part
    return np.packbits(bits,axis=1,bitorder='little').tobytes()

def compressor(raw):
    try:
        import deflate
        return deflate.zlib_compress(raw,12)
    except ImportError:
        # Linux test fallback uses the same native libdeflate implementation if available.
        try:
            import ctypes as C,ctypes.util
            lib=C.CDLL(ctypes.util.find_library('deflate'));lib.libdeflate_alloc_compressor.argtypes=[C.c_int];lib.libdeflate_alloc_compressor.restype=C.c_void_p
            lib.libdeflate_zlib_compress.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t];lib.libdeflate_zlib_compress.restype=C.c_size_t
            lib.libdeflate_free_compressor.argtypes=[C.c_void_p]; comp=lib.libdeflate_alloc_compressor(12);out=C.create_string_buffer(len(raw)+65536)
            if not comp:raise RuntimeError('libdeflate allocation failed')
            try:n=lib.libdeflate_zlib_compress(comp,raw,len(raw),out,len(out))
            finally:lib.libdeflate_free_compressor(comp)
            if n:return out.raw[:n]
        except (OSError,TypeError,AttributeError):pass
        return zlib.compress(raw,9)

def pack(raw,c,comp):
    slot=c['slot'];require(len(comp)<=slot,'Compressed data too large')
    if slot-len(comp)>4095:comp=comp[:2]+b'\x00\x00\x00\xff\xff'*((slot-len(comp)-255)//5)+comp[2:]
    pad=slot-len(comp);require(0<=pad<=4095,'Padding overflow')
    h=int.from_bytes(bytes.fromhex(c['header']),'little');h=(h&~((63<<24)|(4095<<52)))|(32<<24)|(pad<<52)
    obj=zlib.decompressobj();require(obj.decompress(comp)+obj.flush()==raw and obj.eof and not obj.unused_data and not obj.unconsumed_tail,'Compression check failed')
    return h.to_bytes(8,'little'),comp+bytes(pad)

def plan(char,targets_zip,capture_zip,hue,sat,light,include_tail=False,region='all',preview=None):
    require(all(math.isfinite(x) for x in (hue,sat,light)) and -45<=hue<=45 and -50<=sat<=50 and -25<=light<=25,'HSL outside safe pilot range')
    patches=[]; zero=(hue,sat,light)==(0,0,0)
    with zipfile.ZipFile(targets_zip) as dz,zipfile.ZipFile(capture_zip) as cz:
        for tex in TARGETS:
            if not tex['label'].startswith(char+'_') or region!='all' and '_'+region+'_' not in tex['label']:continue
            d=dz.read(tex['dds']);require(sha(d)==tex['dds_sha'],'DDS SHA mismatch')
            require(d[:4]==b'DDS ' and struct.unpack_from('<II',d,12)==(1024,512) and struct.unpack_from('<I',d,28)[0]==6 and struct.unpack_from('<I',d,128)[0]==99,'DDS format mismatch')
            m=[];off=148
            for i in range(6):
                w,h=512>>i,1024>>i;n=w*h;lin=d[off:off+n];off+=n;m.append(lin)
            require(off==len(d),'DDS length mismatch')
            for j,c in enumerate(tex['chunks']):
                old=cz.read(c['member']);require(sha(old)==c['sha256'],'Capture SHA mismatch')
                oh=bytes.fromhex(c['header']); nh,nd=oh,old
                if not zero and (j or include_tail):
                    if j==0:levels=[(3,4096,12),(4,2048,10),(5,1536,9)]
                    else:levels=[(3-j,0,12)]
                    stock=zlib.decompress(old[:c['slot']-c['pad']]) if c['flags']==32 else None
                    if j and stock is not None:
                        i=3-j;require(stock==swizzle_gfx10(m[i],(512>>i)//4,(1024>>i)//4,16,0,12),'Stock DDS mismatch')
                    chosen=None
                    for step in (1,2,3,4,6,8):
                        raw=bytearray(stock if stock is not None else bytes(c['virtual_span'])); errs=[]; images=[]
                        for i,pos,bl in levels:
                            w,h=512>>i,1024>>i;new=endpoints(m[i],hue,sat,light,step)
                            a,b=rgba(m[i],d[:148],w,h),rgba(new,d[:148],w,h)
                            require(np.array_equal(a[:,:,3],b[:,:,3]),'Alpha changed')
                            target=hsl(a[:,:,:3].astype(float)/255,hue,sat,light)*255
                            err=np.abs(b[:,:,:3].astype(float)-target);errs.append((float(err.mean()),float(np.percentile(err,95))))
                            images.append(b)
                            sw=swizzle_gfx10(new,w//4,h//4,16,0,bl);raw[pos:pos+len(sw)]=sw
                        if j==0:
                            # Diagnostic only: same tiny tail reconstruction used in successful blue test.
                            small=np.frombuffer(new,np.uint8).reshape(8,4,16)
                            raw[1280:1408]=small[::2,::2].tobytes();raw[1024:1056]=small[::4,::4].tobytes()
                        raw=bytes(raw);require(len(raw)==c['virtual_span'],'Wrong raw span')
                        comp=compressor(raw)
                        if len(comp)<=c['slot'] and max(x[0] for x in errs)<=5 and max(x[1] for x in errs)<=12:
                            chosen=(raw,comp,step,errs,images);break
                    require(chosen is not None,f'{tex["label"]} chunk {c["index"]}: cannot fit without exceeding RGB error limits; no writes')
                    raw,comp,step,errs,images=chosen;nh,nd=pack(raw,c,comp)
                    print(f'{tex["label"]} chunk {c["index"]}: {len(comp)}/{c["slot"]}, quantization={step}, RGB MAE={max(x[0] for x in errs):.2f}, p95={max(x[1] for x in errs):.2f}',flush=True)
                    if preview is not None and j==3:
                        preview.mkdir(parents=True,exist_ok=True);Image.fromarray(images[0]).save(preview/(tex['label']+'.png'))
                elif not zero:print(f'{tex["label"]} chunk {c["index"]}: stock tail retained',flush=True)
                patches.append((tex,c,oh,old,nh,nd))
    return patches

def guard():
    if os.name=='nt':
        out=subprocess.check_output(['tasklist','/FO','CSV','/NH'],text=True,errors='replace',creationflags=0x08000000)
        require(not any(row and row[0].lower() in ('larp.exe','game_scarlett_master.exe') for row in csv.reader(out.splitlines())),'Close GTA VI / Larp first')

def transact(game,char,patches,mode,journal):
    # Journal records only hashes of previous accepted patches; stock source is the verified capture.
    # Atomic pending journal covers interruption between stores; unknown bytes fail closed.
    path=journal; previous=json.loads(path.read_text()) if path.exists() else {}; require(not previous or previous.get('game')==str(game.resolve()),'Journal belongs to another game installation')
    entries=previous.get('entries',{}); writes=[]; new_entries=dict(entries); handles={}
    try:
        for tex,c,oh,od,nh,nd in patches:
            rel=tex['rel']; key=rel+':'+str(c['index']); f=handles.get(rel)
            if f is None:
                p=game/rel;require(p.stat().st_size==tex['size'],'Store size mismatch');f=p.open('rb' if mode=='status' else 'r+b');handles[rel]=f;require(read_at(f,0,4)==b'RDS5','Wrong store magic')
            hoff=24+c['index']*8; poff=c['physical']; h=read_at(f,hoff,8);data=read_at(f,poff,len(od)); sig=sha(h+data); stock=sha(oh+od); planned=sha(nh+nd)
            allowed={stock,planned,*entries.get(key,[])};require(sig in allowed,f'Unknown live chunk {key}; restore diagnostic or original backup first')
            # Immutable physical addressing bits; next header might be another target, so compare physical address only.
            nxt=read_at(f,hoff+8,8);require(nxt[:3]==bytes.fromhex(c['next_header'])[:3],'Next physical offset mismatch')
            print(key,'stock' if sig==stock else 'modified',flush=True)
            if mode!='status':
                dest=(oh,od) if mode=='restore' else (nh,nd);writes.extend([(f,poff,data,dest[1]),(f,hoff,h,dest[0])]);new_entries[key]=list({sig,sha(dest[0]+dest[1]),stock})
        if mode=='status':return
        def save(entries):
            tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps({'game':str(game.resolve()),'entries':entries},indent=2));os.replace(tmp,path)
        # Capture remains the immutable backup; journal tracks authorized prior data.
        save(new_entries)
        for f,off,old,new in writes:require(read_at(f,off,len(old))==old,'Game changed during preflight')
        try:
            for f,off,old,new in writes:f.seek(off);require(f.write(new)==len(new),'Short write')
            for f in handles.values():f.flush();os.fsync(f.fileno())
            for f,off,old,new in writes:require(read_at(f,off,len(new))==new,'Readback mismatch')
        except BaseException:
            for f,off,old,new in writes:f.seek(off);f.write(old)
            for f in handles.values():f.flush();os.fsync(f.fileno())
            for f,off,old,new in writes:require(read_at(f,off,len(old))==old,'Rollback failed: DO NOT LAUNCH')
            raise
        print('Verified',mode,flush=True)
    finally:
        for f in handles.values():f.close()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('character',choices=['jason','lucia']);p.add_argument('mode',choices=['plan','apply','restore','status']);p.add_argument('--hue',type=float,default=0);p.add_argument('--sat',type=float,default=0);p.add_argument('--light',type=float,default=0);p.add_argument('--region',choices=['all','upper','lower'],default='all');p.add_argument('--include-tail',action='store_true',help='Diagnostic: reconstruct BCPack tail; two tiny mip regions approximated');p.add_argument('--game',type=Path,default=GAME);p.add_argument('--targets',type=Path,help='Optional verified local DDS ZIP (requires --capture)');p.add_argument('--capture',type=Path,help='Optional verified local chunk ZIP (requires --targets)');p.add_argument('--journal',type=Path,default=Path('body_hsl_journal.json'));p.add_argument('--preview',type=Path);a=p.parse_args()
    if a.mode!='plan' and a.game is None:
        p.error('--game is required for apply, restore and status modes')
    if a.mode!='plan':guard()
    if (a.targets is None) != (a.capture is None):
        p.error('--targets and --capture must be supplied together')
    if a.targets is None:
        if a.game is not None:
            from body_extract import ensure_body_assets
            a.targets,a.capture=ensure_body_assets(a.game,a.character,log=print)
        else:
            a.targets,a.capture=Path('body_targets.zip'),Path('body_chunk_capture.zip')
            if not (a.targets.is_file() and a.capture.is_file()):
                p.error('Select --game for automatic stock extraction or supply both local ZIPs')
    hsl_args=(0,0,0) if a.mode in ('restore','status') else (a.hue,a.sat,a.light)
    patches=plan(a.character,a.targets,a.capture,*hsl_args,a.include_tail,a.region,a.preview)
    if a.mode!='plan':transact(a.game,a.character,patches,a.mode,a.journal)


# Editor adapter. Original captures are extracted from the selected game, never shipped.
ROOT=Path(__file__).resolve().parent

def editor_plan(game,char,cfg,log=lambda m:None):
    guard()
    from body_extract import ensure_body_assets
    targets,capture=ensure_body_assets(game,char,log=log)
    vals=settings(cfg)
    log('Preparing body HSL chunks (all variants and mips; beta tail reconstruction)…')
    patches=plan(char,targets,capture,*vals,include_tail=True)
    require(len(patches)==(8 if char=='jason' else 16),'Incomplete body plan')
    journal=ROOT/'body_hsl_journal.json'
    transact(Path(game),char,patches,'status',journal)
    return patches,journal

def register_stock(game,patches,backup_dir):
    # Register the authenticated capture originals, never a currently tinted live slice.
    bdir=Path(backup_dir);bdir.mkdir(parents=True,exist_ok=True);mpath=bdir/'manifest.json'
    manifest=json.loads(mpath.read_text('utf-8')) if mpath.is_file() else {'version':1,'slices':[]}
    pending=[]
    for tex,c,oh,od,nh,nd in patches:
        for suffix,off,raw in [('hdr',24+c['index']*8,oh),('data',c['physical'],od)]:
            rel=tex['rel'];length=len(raw);digest=sha(raw)
            exact=[e for e in manifest['slices'] if (e['rel'],e['off'],e['length'])==(rel,off,length)]
            if exact:
                require(len(exact)==1,'Duplicate body backup entry')
                e=exact[0];require(e['sha256']==digest and (bdir/e['file']).read_bytes()==raw,'Existing body stock backup mismatch')
                continue
            require(not any(e['rel']==rel and max(e['off'],off)<min(e['off']+e['length'],off+length) for e in manifest['slices']),'Overlapping body backup slice')
            tag=f'body_{tex["label"]}_{c["index"]}_{suffix}'
            name=f'body_{len(manifest["slices"]):04d}_{digest[:16]}.bin'
            manifest['slices'].append(dict(rel=rel,off=off,length=length,tag=tag,file=name,sha256=digest))
            pending.append((bdir/name,raw))
    for path,raw in pending:
        if path.exists():require(path.read_bytes()==raw,'Existing body backup file mismatch')
        else:
            with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    if pending:
        tmp=mpath.with_suffix('.body.tmp')
        with tmp.open('w',encoding='utf-8') as f:json.dump(manifest,f,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(tmp,mpath)
    return manifest

def editor_apply(game,char,prepared,backup_dir):
    guard()
    patches,journal=prepared
    transact(Path(game),char,patches,'status',journal)
    register_stock(game,patches,backup_dir)
    transact(Path(game),char,patches,'apply',journal)
    return len(patches)

def editor_restore(game,char,backup_dir):
    prepared=editor_plan(game,char,{'body_skin':{}})
    patches,journal=prepared
    register_stock(game,patches,backup_dir)
    transact(Path(game),char,patches,'restore',journal)
    return len(patches)


if __name__=='__main__':main()
