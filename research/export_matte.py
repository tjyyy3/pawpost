"""Convert a locally inspected BiRefNet-lite matting checkout to browser ONNX.

Provide --source containing the four files described in research/README.md.
No remote modules, torch pickles, downloads or global configuration changes.
"""
import argparse
from pathlib import Path
import sys
import types

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper
from PIL import Image
from safetensors.torch import load_file
import torch
from torch import nn
from torch.nn import functional as F
from torchvision import transforms
from torchvision.ops import deform_conv2d


def grid_conv(input, offset, weight, bias, padding, mask, stride):
    """A fixed-size, single-image deformable convolution for browser ORT.

    Map sample positions to standard ONNX GridSample. Split tall outputs by
    spatial rows so that a 7×7 kernel doesn't allocate one enormous feature map.
    """
    _, channels, h, w = [int(i) for i in input.shape]
    outputs, _, ky, kx = [int(i) for i in weight.shape]
    oh, ow = (int(i) for i in offset.shape[-2:])
    py, px = padding if isinstance(padding,tuple) else (padding,padding)
    sy, sx = stride
    points = ky*kx
    off = offset.view(1,points,2,oh,ow)
    y = torch.arange(oh).view(1,1,oh,1)*sy-py
    x = torch.arange(ow).view(1,1,1,ow)*sx-px
    dx = torch.arange(points).remainder(kx).view(1,points,1,1)
    dy = torch.div(torch.arange(points),kx,rounding_mode="floor").view(1,points,1,1)
    gx = (off[:,:,1]+x+dx+.5)*(2.0/w)-1
    gy = (off[:,:,0]+y+dy+.5)*(2.0/h)-1
    tile = max(1, 8000000//(points*channels*ow))
    chunks = []
    matrix = weight.reshape(outputs,channels*points,1,1)
    for top in range(0,oh,tile):
        bottom=min(oh,top+tile)
        grid=torch.stack((gx[:,:,top:bottom],gy[:,:,top:bottom]),dim=-1)
        found=F.grid_sample(input,grid.reshape(1,points*(bottom-top),ow,2),
                            mode="bilinear",padding_mode="zeros",align_corners=False)
        samples=found.reshape(1,channels,points,bottom-top,ow)*mask[:,None,:,top:bottom]
        chunks.append(F.conv2d(samples.reshape(1,channels*points,bottom-top,ow),matrix,bias))
    return chunks[0] if len(chunks)==1 else torch.cat(chunks,dim=2)


def verify_operator():
    torch.manual_seed(271)
    for k in (1,3,7):
        x = torch.randn(1,4,16,15)
        offset = torch.randn(1,2*k*k,16,15)*.31
        weight = torch.randn(7,4,k,k)
        mask = torch.rand(1,k*k,16,15)
        bias = torch.rand(7)
        args = dict(input=x,offset=offset,weight=weight,mask=mask,bias=bias,padding=k//2,stride=(1,1))
        y = deform_conv2d(**args)
        z = grid_conv(**args)
        torch.testing.assert_close(y,z,rtol=.0001,atol=.0001)
        print("kernel",k,"max abs error",float((z-y).abs().max()),flush=True)


def load_model(source):
    local=types.ModuleType("localmatte")
    local.__path__=[str(source.resolve())]
    sys.modules["localmatte"]=local
    from localmatte import birefnet
    model=birefnet.BiRefNet(bb_pretrained=False)
    state=load_file(str(source/"model.safetensors"),device="cpu")
    model.load_state_dict(state,strict=True)
    model.eval().float()
    birefnet.deform_conv2d=grid_conv
    return model


class Alpha(nn.Module):
    def __init__(self,model):
        super().__init__()
        self.net=model

    def forward(self,pixels):
        return self.net(pixels)[-1].sigmoid()


def pack_half(raw, dest):
    """FP16 storage only. Re-expand large weights to FP32 before CPU operators."""
    graph=onnx.load(str(raw))
    extra=[]
    for data in graph.graph.initializer:
        if data.data_type!=TensorProto.FLOAT or np.prod(data.dims)<128:
            continue
        a=numpy_helper.to_array(data)
        if not np.isfinite(a).all() or np.abs(a).max()>65504:
            continue
        name=data.name
        data.CopyFrom(numpy_helper.from_array(a.astype(np.float16),name+"_half"))
        extra.append(helper.make_node("Cast",[name+"_half"],[name],to=TensorProto.FLOAT))
    old=list(graph.graph.node)
    del graph.graph.node[:]
    graph.graph.node.extend(extra+old)
    onnx.checker.check_model(graph)
    onnx.save(graph,str(dest))
    print("Compressed",len(extra),"float initializers",dest.stat().st_size,flush=True)


def run(source,out,side):
    verify_operator()
    out.mkdir(exist_ok=True,parents=True)
    torch.set_num_threads(5)
    torch.set_num_interop_threads(1)
    model=Alpha(load_model(source)).eval()
    photo=Image.open(Path(__file__).resolve().parents[1]/"web/assets/pictures/milo.webp").convert("RGB")
    transform=transforms.Compose([transforms.Resize((side,side)),transforms.ToTensor(),
                                 transforms.Normalize([.485,.456,.406],[.229,.224,.225])])
    x=transform(photo).unsqueeze(0)
    raw=out/f"matte-{side}-float.onnx"
    with torch.no_grad():
        print("Exporting",side,flush=True)
        torch.onnx.export(model,x,str(raw),input_names=['pixels'],output_names=['alpha'],
                          opset_version=17,do_constant_folding=True,dynamic_axes=None)
    print("Raw",raw.stat().st_size,flush=True)
    pack_half(raw,out/f"matte-{side}.onnx")


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--side',type=int,default=512)
    run(**vars(p.parse_args()))
