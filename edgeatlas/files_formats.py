import binascii
import re
import struct
import xml.etree.ElementTree as ET

import yaml
from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException

RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"{stem}{n}" for stem in ("COM","LPT") for n in "123456789¹²³")}
WIN_FORBIDDEN = set('<>:"/\\|?*')


def component(value, profile):
    if not value or value in {".",".."} or any(0xd800 <= ord(c) <= 0xdfff for c in value):
        return False
    if profile == "posix":
        return "/" not in value and "\0" not in value and len(value.encode("utf-8")) <= 255
    if profile == "portable":
        return bool(re.fullmatch(r"[A-Za-z0-9._-]+", value)) and not value.startswith("-") and component(value,"windows")
    if profile == "windows":
        return (not any(ord(c)<32 or c in WIN_FORBIDDEN for c in value)
                and not value.startswith(" ") and not value.endswith((".", " "))
                and value.split(".",1)[0].rstrip(" ").upper() not in RESERVED
                and len(value.encode("utf-16-le")) // 2 <= 255)
    raise ValueError("unknown filename profile")


def relative_path(value, profile):
    if not value or len(value.encode("utf-8","surrogatepass")) > 1024:
        return False
    separator = "\\" if profile=="windows" else "/"
    return all(component(part,profile) for part in value.split(separator))


def xml_value(operation, value):
    from .reference import typed
    try:
        root = SafeET.fromstring(value, forbid_dtd=True, forbid_entities=True, forbid_external=True)
        if operation=="xml.safe_root":
            return typed("text",root.tag)
        return typed("text","".join(root.itertext()))
    except (ET.ParseError,DefusedXmlException,UnicodeError,ValueError):
        return typed("error","invalid_xml")


def yaml_value(operation, value):
    from .reference import typed
    try:
        count = 0
        depth = 0
        for event in yaml.parse(value, Loader=yaml.BaseLoader):
            count += 1
            if count > 512 or isinstance(event,yaml.AliasEvent) or getattr(event,"anchor",None) or getattr(event,"tag",None):
                raise ValueError("unsupported event")
            if isinstance(event,yaml.DocumentStartEvent) and (event.version or event.tags):
                raise ValueError("directives not supported")
            if isinstance(event,(yaml.SequenceStartEvent,yaml.MappingStartEvent)):
                depth += 1
                if depth > 4:
                    raise ValueError("nesting limit")
            if isinstance(event,(yaml.SequenceEndEvent,yaml.MappingEndEvent)):
                depth -= 1
        root = yaml.compose(value, Loader=yaml.BaseLoader)
        if operation=="yaml.safe_scalar" and isinstance(root,yaml.ScalarNode):
            return typed("text",root.value)
        if operation=="yaml.safe_sequence" and isinstance(root,yaml.SequenceNode) and all(isinstance(n,yaml.ScalarNode) for n in root.value):
            return typed("string_list",[n.value for n in root.value])
        if operation=="yaml.safe_mapping" and isinstance(root,yaml.MappingNode):
            keys=set()
            rows=[]
            for key, val in root.value:
                if not isinstance(key,yaml.ScalarNode) or not isinstance(val,yaml.ScalarNode) or key.value in keys or key.value=="<<":
                    raise ValueError("non-scalar, duplicate or merge key")
                keys.add(key.value)
                rows.append([key.value,val.value])
            return typed("rows",sorted(rows))
        raise ValueError("wrong root node or unsupported collection")
    except (yaml.YAMLError,ValueError,RecursionError,UnicodeError):
        return typed("error","invalid_yaml")


def png_header(raw):
    if len(raw) != 33 or raw[:8] != b"\x89PNG\r\n\x1a\n" or raw[8:16] != b"\0\0\0\rIHDR":
        raise ValueError("PNG prefix")
    if binascii.crc32(raw[12:29]) != int.from_bytes(raw[29:33],"big"):
        raise ValueError("PNG CRC")
    width,height,depth,color,compression,filtering,interlace=struct.unpack(">IIBBBBB",raw[16:29])
    allowed={0:{1,2,4,8,16},2:{8,16},3:{1,2,4,8},4:{8,16},6:{8,16}}
    if not 1<=width<=0x7fffffff or not 1<=height<=0x7fffffff or depth not in allowed.get(color,()) or compression or filtering or interlace not in (0,1):
        raise ValueError("PNG fields")
    return {"width":width,"height":height,"bit_depth":depth,"color_type":color,"interlace":interlace}


def gif_header(raw):
    if len(raw)!=13 or raw[:6] not in {b"GIF87a",b"GIF89a"}:
        raise ValueError("GIF prefix")
    width,height,packed,background,aspect=struct.unpack("<HHBBB",raw[6:13])
    if not width or not height:
        raise ValueError("GIF dimensions")
    table=2**((packed&7)+1) if packed&128 else 0
    if table and background>=table:
        raise ValueError("GIF background index")
    return {"width":width,"height":height,"version":raw[3:6].decode("ascii"),"global_entries":table,"background":background,"aspect":aspect}


def wave_pcm(raw):
    if len(raw)<44 or raw[:4]!=b"RIFF" or raw[8:16]!=b"WAVEfmt " or raw[16:20]!=b"\x10\0\0\0" or raw[36:40]!=b"data":
        raise ValueError("WAVE prefix")
    riff=int.from_bytes(raw[4:8],"little")
    format_tag,channels,rate,byte_rate,align,bits=struct.unpack("<HHIIHH",raw[20:36])
    size=int.from_bytes(raw[40:44],"little")
    if format_tag!=1 or channels not in (1,2) or bits not in (8,16) or not 1<=rate<=192000:
        raise ValueError("PCM subset")
    if align!=channels*(bits//8) or byte_rate!=rate*align or size%align:
        raise ValueError("PCM arithmetic")
    if len(raw)!=44+size+(size%2) or riff!=len(raw)-8 or (size%2 and raw[-1]!=0):
        raise ValueError("RIFF size or padding")
    return {"channels":channels,"sample_rate":rate,"bits_per_sample":bits,"frames":size//align,"data_bytes":size}


def evaluate_files_formats(operation,kind,value):
    from .reference import typed
    if operation.startswith("fs.") and kind=="path_text":
        profile,mode=operation.split(".")[1].split("_")
        return typed("boolean",component(value,profile) if mode=="component" else relative_path(value,profile))
    if operation.startswith("xml.") and kind=="xml_text":
        return xml_value(operation,value)
    if operation.startswith("yaml.") and kind=="yaml_text":
        return yaml_value(operation,value)
    if operation.startswith("media.") and kind=="bytes_hex" and re.fullmatch(r"(?:[0-9a-f]{2})*",value):
        try:
            parser={"media.png_ihdr":png_header,"media.gif_screen":gif_header,"media.wave_pcm":wave_pcm}[operation]
            return typed("metadata",parser(bytes.fromhex(value)))
        except (ValueError,struct.error):
            return typed("error","invalid_header")
    raise ValueError(f"unsupported files/formats operation: {operation}/{kind}")
