import argparse
import collections
import hashlib
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from edgeatlas.model import ROOT, OPERATIONS, canonical, load_cases, validate_cases
from edgeatlas.reference import typed

VERSION="0.3.0"
BASE={"ENC":1437,"FMT":87,"FS":0,"MED":0}
cases=[]
counters=collections.Counter()
seen=set()
DESCRIPTIONS={
    "encoding.utf32le_encode":("Точное кодирование скалярных значений UTF-32LE без BOM.","Exact UTF-32LE scalar encoding without added BOM."),
    "encoding.utf32be_encode":("Точное кодирование скалярных значений UTF-32BE без BOM.","Exact UTF-32BE scalar encoding without added BOM."),
    "encoding.utf32le_decode":("Строгое декодирование UTF-32LE без удаления BOM.","Strict UTF-32LE decoding without stripping BOM."),
    "encoding.utf32be_decode":("Строгое декодирование UTF-32BE без удаления BOM.","Strict UTF-32BE decoding without stripping BOM."),
    "fs.posix_component":("UTF-8 компонент до 255 байтов, без NUL, / и специальных точек.","UTF-8 component up to 255 bytes, no NUL, / or special dot names."),
    "fs.windows_component":("Ограниченный профиль Win32: запрещённые символы, устройства, пробелы, длина UTF-16.","Conservative Win32 profile: forbidden characters, devices, spaces and UTF-16 length."),
    "fs.portable_component":("Переносимый ASCII-компонент без зарезервированных имён и ведущего дефиса.","Portable ASCII component without reserved names or leading hyphen."),
    "fs.posix_relative":("Строго относительный путь с /, без пустых или навигационных компонентов.","Strict relative slash path, no empty or navigation components."),
    "fs.windows_relative":("Строго относительный Win32-путь с обратной косой чертой, без дисков и устройств.","Strict relative Win32 backslash path, no drives or devices."),
    "fs.portable_relative":("Переносимый относительный ASCII-путь с / и ограниченными компонентами.","Portable relative ASCII slash path with restricted components."),
    "xml.safe_root":("Один XML-документ без DTD, сущностей пользователя и внешних ресурсов; расширенное имя корня.","Single XML document without DTD, user entities or external resources; expanded root name."),
    "xml.safe_text":("Текстовое содержимое безопасного XML, включая текст дочерних узлов.","Text content of safe XML including child text."),
    "yaml.safe_scalar":("Один YAML-скаляр как строка, без тегов, директив, якорей и псевдонимов.","One YAML scalar as a string, without tags, directives, anchors or aliases."),
    "yaml.safe_sequence":("Плоская последовательность строк YAML, без неявного преобразования типов.","Flat YAML string sequence without implicit type coercion."),
    "yaml.safe_mapping":("Плоское отображение строк YAML с уникальными ключами, сортировка по ключу.","Flat YAML string mapping with unique keys, sorted by key."),
    "media.png_ihdr":("Только 33-байтовый префикс PNG: сигнатура, IHDR, поля и CRC.","Only the 33-byte PNG signature/IHDR prefix, fields and CRC."),
    "media.gif_screen":("Только 13-байтовый префикс GIF: версия и экранный дескриптор.","Only the 13-byte GIF version and logical screen descriptor prefix."),
    "media.wave_pcm":("Минимальный RIFF/WAVE PCM без дополнительных chunks; длины, арифметика и padding.","Minimal RIFF/WAVE PCM without extra chunks; lengths, arithmetic and padding."),
}


def add(op,tag,ru,en,kind,value,out_kind,out,derived=False):
    key=canonical([op,kind,value])
    if key in seen:
        raise ValueError(f"duplicate vector {op} {value!r}")
    seen.add(key)
    meta=OPERATIONS[op]
    cat=meta["category"]
    counters[cat]+=1
    cid=BASE[cat]+counters[cat]
    desc=DESCRIPTIONS[op]
    case={
        "id":f"EA-{cat}-{cid:06d}","revision":1,"schema_version":VERSION,
        "category":cat,"subcategory":op.split(".")[1],"tags":[tag],
        "title":{"ru":ru,"en":en},"description":{"ru":desc[0],"en":desc[1]},
        "input":typed(kind,value),"operation":op,
        "expectations":[{"scope":meta["scope"],"profile":meta["profile"],"assertion":"equals","value":typed(out_kind,out),"reference":meta["reference"]}],
        "provenance":{"kind":"original","method":"derived-fixture" if derived else "authored-fixture","reference":meta["reference"]},
        "license":"CC0-1.0","verification":{"status":"verified","method":"explicit-expected-reference-check","runtime":"CPython 3.12 / Unicode 15.0.0"},
        "status":"active","risk":"ordinary","introduced_in":VERSION,
    }
    facts={}
    for label,k,v in (("input",kind,value),("expected",out_kind,out)):
        if k=="bytes_hex":
            raw=bytes.fromhex(v)
            facts[label]={"length":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    if facts:
        case["byte_facts"]=facts
    cases.append(case)


def utf32():
    scalars={0,1,9,10,13,31,32,33,45,48,65,90,97,122,126,127,128,129,160,169,173,191,192,223,233,255,256,
        0x301,0x34f,0x3a9,0x410,0x451,0x5d0,0x627,0x660,0x7ff,0x800,0x801,0x905,0xe01,0x1100,0x200b,
        0x200d,0x2028,0x2029,0x202e,0x2060,0x20ac,0x3042,0x4e00,0x9fff,0xac00,0xd7fe,0xd7ff,0xe000,0xe001,
        0xf8ff,0xfdd0,0xfdef,0xfe0f,0xfeff,0xfffd,0xfffe,0xffff,0x10000,0x10001,0x103ff,0x10400,0x1d11e,
        0x1f1ea,0x1f600,0x1f680,0x1fffe,0x1ffff,0x20000,0x2ffff,0x3ffff,0x10fffd,0x10fffe,0x10ffff}
    scalars.update(plane*0x10000+n for plane in range(1,17) for n in (0xfffe,0xffff))
    for order in ("little","big"):
        codec="utf32le" if order=="little" else "utf32be"
        for n in sorted(scalars):
            raw=n.to_bytes(4,order).hex()
            for direction,ik,iv,ok,ov in (("encode","unicode_text",chr(n),"bytes_hex",raw),("decode","bytes_hex",raw,"unicode_text",chr(n))):
                add(f"encoding.{codec}_{direction}","scalar-boundary",f"{codec} U+{n:04X}",f"{codec} U+{n:04X}",ik,iv,ok,ov,True)
        for n in (0xd800,0xd801,0xdbfe,0xdbff,0xdc00,0xdc01,0xdffe,0xdfff,0x110000,0x110001,0x1fffff,0x7fffffff,0x80000000,0xffffffff):
            raw=n.to_bytes(4,order).hex()
            add(f"encoding.{codec}_decode","malformed",f"Недопустимый скаляр 0x{n:x}",f"Invalid scalar 0x{n:x}","bytes_hex",raw,"error","invalid_encoding",True)
        for raw in ("00","0000","000000","0102030405","0000000000","000000000000","00000000000000"):
            add(f"encoding.{codec}_decode","truncated",f"Неполная единица {raw}",f"Partial code unit {raw}","bytes_hex",raw,"error","invalid_encoding")
        for value in ("","A\0B","e\u0301","👩‍💻","\ufeffA","\r\n"):
            raw=b"".join(ord(c).to_bytes(4,order) for c in value).hex()
            add(f"encoding.{codec}_encode","sequence",f"Строка {value!r}",f"String {value!r}","unicode_text",value,"bytes_hex",raw,True)
            add(f"encoding.{codec}_decode","sequence",f"Байты {raw or 'empty'}",f"Bytes {raw or 'empty'}","bytes_hex",raw,"unicode_text",value,True)


def files():
    profiles=["posix","windows","portable"]
    allowed_ascii=set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
    forbidden=set('<>:"/\\|?*')
    for pos in ("middle","suffix"):
        for n in range(128):
            c=chr(n)
            value="q"+c+"z" if pos=="middle" else "qz"+c
            for profile in profiles:
                if canonical([f"fs.{profile}_component","path_text",value]) in seen:
                    continue
                posix=n!=0 and c!="/"
                win=n>=32 and c not in forbidden and not (pos=="suffix" and c in ". ")
                port=c in allowed_ascii and win
                ok={"posix":posix,"windows":win,"portable":port}[profile]
                add(f"fs.{profile}_component","ascii-position",f"{profile}: U+{n:04X}, {pos}",f"{profile}: U+{n:04X}, {pos}","path_text",value,"boolean",ok,True)
    entries=[
        ("",False,False,False),(".",False,False,False),("..",False,False,False),("...",True,False,False),(".hidden",True,True,True),
        ("-option",True,True,False),("_file",True,True,True),(" leading",True,False,False),("trailing ",True,False,False),("trailing.",True,False,False),
        ("a b",True,True,False),("a..b",True,True,True),("data.tar.gz",True,True,True),("AUXiliary",True,True,True),
        ("CONSOLE",True,True,True),("COM0",True,True,True),("COM10",True,True,True),("LPT0",True,True,True),("LPT10",True,True,True),
        ("é",True,True,False),("e\u0301",True,True,False),("файл",True,True,False),("資料",True,True,False),("😀",True,True,False),
        ("a\u200db",True,True,False),("a\u202eb",True,True,False),("a\u00a0",True,True,False),("a\u3000",True,True,False),
        ("a\u007f",True,True,False),("a\u0085",True,True,False),("a\n",True,False,False),("a\\b",True,False,False),
        ("a/b",False,False,False),("a:b",True,False,False),("NULx.txt",True,True,True),("CON .txt",True,False,False),
        ("COM１",True,True,False),("LPT⁴",True,True,False),("a"*254,True,True,True),("a"*255,True,True,True),("a"*256,False,False,False),
        ("é"*127,True,True,False),("é"*128,False,True,False),("é"*255,False,True,False),("é"*256,False,False,False),
        ("😀"*63,True,True,False),("😀"*64,False,True,False),("😀"*127,False,True,False),("😀"*128,False,False,False),
        ("界"*85,True,True,False),("界"*86,False,True,False),("界"*255,False,True,False),("界"*256,False,False,False),
        ("😀"*127+"a",False,True,False),("😀"*127+"ab",False,False,False),
    ]
    for device in ["CON","PRN","AUX","NUL"]+[f"{stem}{x}" for stem in ("COM","LPT") for x in "123456789¹²³"]:
        for name in (device,device.lower()+".txt",device+".tar.gz"):
            entries.append((name,True,False,False))
    for value,*expected in entries:
        for profile,ok in zip(profiles,expected):
            op=f"fs.{profile}_component"
            if canonical([op,"path_text",value]) not in seen:
                show=repr(value) if len(value)<40 else f"{len(value)} symbols, U+{ord(value[0]):04X}"
                add(op,"component-boundary",f"{profile}: {show}",f"{profile}: {show}","path_text",value,"boolean",ok)
    common=[("file",True),("a{sep}b",True),("a{sep}b{sep}c",True),(".hidden{sep}file",True),("a{sep}",False),("{sep}a",False),("a{sep}{sep}b",False),("a{sep}.{sep}b",False),("a{sep}..{sep}b",False),("..{sep}a",False),(".{sep}a",False),("",False),(".",False),("..",False)]
    for profile in profiles:
        sep="\\" if profile=="windows" else "/"
        items=[(value.replace("{sep}",sep),ok) for value,ok in common]
        for name, posix, win, portable in entries[:37]:
            ok={"posix":posix,"windows":win,"portable":portable}[profile]
            if name==f"a{sep}b":
                ok=True
            items.append(("safe"+sep+name+sep+"file",ok))
        if profile=="windows":
            items.extend([("C:\\file",False),("C:file",False),("\\\\server\\share",False),("\\\\?\\C:\\file",False),("a/b",False),("a\\b/c",False)])
        elif profile=="posix":
            items.extend([("C:\\file",True),("a\\b",True),("a{sep}b".replace("{sep}",sep),True),("a/b\\c",True)])
        else:
            items.extend([("C:\\file",False),("a\\b",False),("a/b\\c",False)])
        items.extend([(sep.join(["x"*255]*4),True),(sep.join(["x"*255]*4+["a"]),False),(sep.join(["x"*255]*3+["z"*255]),True)])
        for value,ok in items:
            op=f"fs.{profile}_relative"
            if canonical([op,"path_text",value]) not in seen:
                show=repr(value) if len(value)<60 else f"{len(value)} symbols"
                add(op,"relative-path",f"{profile}: {show}",f"{profile}: {show}","path_text",value,"boolean",ok)


def xml_cases():
    names=["a","A","_root","root_1","a-b","a.b","x0","é","e\u0301","имя","根","δοκιμή","名","العربية","नमूना","한글","ö","a·b"]
    for name in names:
        for value in (f"<{name}/>",f"<{name}>text</{name}>"):
            add("xml.safe_root","element-name",f"Имя {name!r}: {value!r}",f"Name {name!r}: {value!r}","xml_text",value,"text",name)
    valid_roots=[
        ("<a xmlns='urn:test'/>","{urn:test}a"),("<p:a xmlns:p='urn:x'/>","{urn:x}a"),("<p:a xmlns:p='urn:x' xmlns:q='urn:y'/>","{urn:x}a"),
        ("<a xmlns=''/>","a"),("<?xml version='1.0'?><a/>","a"),("<!--before--><a/><!--after-->","a"),("<?p before?><a/>","a"),("<a x='1' y='2'/>","a"),
        ("<a x='&lt;&amp;'/>","a"),("<a>\r\n<b/></a>","a"),("\ufeff<a/>","a"),("<a xmlns:p='urn:p' p:x='1' x='2'/>","a"),
        ("<a>é😀</a>","a"),("<a><![CDATA[<nested>]]></a>","a"),("<a xmlns='urn:x'><b xmlns=''/></a>","{urn:x}a"),
        ("<a xmlns:x='urn:x'><x:b/></a>","a"),("<a xml:lang='en'/>","a")
    ]
    for value,out in valid_roots:
        add("xml.safe_root","namespace-syntax",f"Корень {value!r}",f"Root {value!r}","xml_text",value,"text",out)
    invalid=[""," ","<a>","<a></b>","<a/><b/>","<1a/>","<-a/>","<.a/>","<a b/>","<a x=1/>","<a x='1' x='2'/>","<x:a/>","<a xmlns:x=''/>",
        "<a>bare &</a>","<a>&unknown;</a>","<a><</a>","<a>]]></a>","<a><!--a--b--></a>","<a><!--unfinished</a>","<a><![CDATA[x</a>",
        "<a>\0</a>","<a>\x01</a>","<a>&#0;</a>","<a>&#xD800;</a>","<a>&#x110000;</a>","<a>\ufffe</a>","<a>\uffff</a>",
        "<!DOCTYPE a><a/>","<!DOCTYPE a [<!ENTITY x 'test'>]><a>&x;</a>","<!DOCTYPE a SYSTEM 'urn:blocked'><a/>",
        "<?xml version='1.0'?>", "before<a/>","<a/>after","<a xmlns:p='urn:x' xmlns:q='urn:x' p:x='1' q:x='2'/>",
        "<a x='unclosed></a>","<a xmlns:xml='urn:wrong'/>","<a xmlns:xmlns='urn:x'/>","<a><!-- -- --></a>"]
    for value in invalid:
        for op in ("xml.safe_root","xml.safe_text"):
            add(op,"rejected",f"Отклонение XML {value!r}",f"Rejected XML {value!r}","xml_text",value,"error","invalid_xml")
    texts=[("<a/>",""),("<a>simple</a>","simple"),("<a>before<b>inner</b>after</a>","beforeinnerafter"),("<a>first<b/>last</a>","firstlast"),
        ("<a>\r\n\r\n</a>","\n\n"),("<a>\r</a>","\n"),("<a>\t  x </a>","\t  x "),("<a>e\u0301</a>","e\u0301"),
        ("<a><![CDATA[<>&]]></a>","<>&"),("<a><![CDATA[a\r\nb]]></a>","a\nb"),("<a>one<!--skip-->two</a>","onetwo"),("<a>one<?p skip?>two</a>","onetwo"),
        ("<a>\ufeff</a>","\ufeff"),("<a>\u2028</a>","\u2028"),("<a>\u0085</a>","\u0085"),
        ("<a>&amp;&lt;&gt;&quot;&apos;</a>","&<>\"'"),("<a>&#13;</a>","\r"),("<a>&#xA;</a>","\n"),("<a>&#x9;</a>","\t"),
        ("<a>&#x1F600;</a>","😀"),("<a>&#x10FFFF;</a>","\U0010ffff"),("<a>&#xFFFD;</a>","\ufffd"),
        ("<a>&#233;</a>","é"),("<a>&#xE9;</a>","é"),("<a>&#X41;</a>",None),("<a>&#x;</a>",None)]
    for value,out in texts:
        add("xml.safe_text","text-content",f"Текст {value!r}",f"Text {value!r}","xml_text",value,"text" if out is not None else "error",out if out is not None else "invalid_xml")
    for number in [9,10,13,32,33,38,60,62,65,127,128,159,160,0x300,0x7ff,0x800,0xd7ff,0xe000,0xfffd,0x10000,0x10ffff]:
        value=f"<a>&#{number};</a>"
        if canonical(["xml.safe_text","xml_text",value]) not in seen:
            add("xml.safe_text","numeric-reference",f"Ссылка U+{number:04X}",f"Reference U+{number:04X}","xml_text",value,"text",chr(number),True)
    for number in [0,1,2,7,8,11,12,14,15,31,0xd800,0xdbff,0xdc00,0xdfff,0xfffe,0xffff,0x110000]:
        value=f"<a>&#{number};</a>"
        if canonical(["xml.safe_text","xml_text",value]) not in seen:
            add("xml.safe_text","invalid-character",f"Невалидная ссылка U+{number:04X}",f"Invalid reference U+{number:04X}","xml_text",value,"error","invalid_xml",True)


def yaml_cases():
    atoms=["true","false","True","FALSE","yes","no","on","off","null","Null","NULL","~","0","00","0123","-0","+1","1.0","1e3","1E+3","0xFF","0o10","0b10",".nan",".inf","-.Inf","2024-01-01","12:34:56","9007199254740993","a_b","é","e\u0301","Привет","日本","😀","a.b","a-b","a/b","a@b"]
    for word in atoms:
        for op,inp,kind,out in [
            ("yaml.safe_scalar",word,"text",word),("yaml.safe_scalar",'"'+word+'"',"text",word),
            ("yaml.safe_sequence",f"[{word}, end]","string_list",[word,"end"]),
            ("yaml.safe_mapping",f"value: {word}","rows",[["value",word]])]:
            if canonical([op,"yaml_text",inp]) not in seen:
                add(op,"string-resolution",f"Строка {inp!r}",f"String {inp!r}","yaml_text",inp,kind,out)
    scalars=[("---\n",""),
        ("''",""),('""',""),("'a''b'","a'b"),('"a\\n b"',"a\n b"),('"a\\t b"',"a\t b"),('"\\0"',"\0"),('"\\r"',"\r"),('"\\x41"',"A"),('"\\u00e9"',"é"),('"\\U0001F600"',"😀"),
        ('"\\N"',"\u0085"),('"\\_"',"\u00a0"),('"\\L"',"\u2028"),('"\\P"',"\u2029"),('"\\e"',"\x1b"),('"\\a"',"\x07"),
        ("hello # comment","hello"),("'hello # comment'","hello # comment"),("|\n  a\n  b\n","a\nb\n"),("|-\n  a\n  b\n","a\nb"),(">\n  a\n  b\n","a b\n"),
        (">-\n  a\n  b\n","a b"),("---\nhello\n...\n","hello"),("a:b","a:b"),("'  padded  '","  padded  "),("'a\\n'","a\\n")]
    for value,out in scalars:
        add("yaml.safe_scalar","scalar-style",f"Скаляр {value!r}",f"Scalar {value!r}","yaml_text",value,"text",out)
    sequences=[("[]",[]),("[a,b]",["a","b"]),("- a\n- b\n",["a","b"]),("[a, b,]",["a","b"]),("['', 'a', 'a']",["","a","a"]),("-\n- x\n",["","x"]),("[null, true, 001]",["null","true","001"]),('["a,b", "x:y"]',["a,b","x:y"]),("[\n a,\n b\n]",["a","b"]),("---\n[a]\n...\n",["a"])]
    for inp,out in sequences:
        add("yaml.safe_sequence","sequence-style",f"Массив {inp!r}",f"Sequence {inp!r}","yaml_text",inp,"string_list",out)
    mappings=[("{}",[]),("{b: 2, a: 1}",[["a","1"],["b","2"]]),("b: 2\na: 1\n",[["a","1"],["b","2"]]),("x: \n",[["x",""]]),("'': v",[["","v"]]),("a: x\nA: y",[["A","y"],["a","x"]]),("é: x\ne\u0301: y",[["e\u0301","y"],["é","x"]]),("k: |\n  line\n",[["k","line\n"]]),("{x: 'a:b', y: 'a,b'}",[["x","a:b"],["y","a,b"]]),("a: true # note\nb: null",[["a","true"],["b","null"]])]
    for inp,out in mappings:
        add("yaml.safe_mapping","mapping-style",f"Отображение {inp!r}",f"Mapping {inp!r}","yaml_text",inp,"rows",out)
    rejected=["&x hi","*x","!sample hi","!!str hello","%YAML 1.2\n---\nx","---\nx\n---\ny","\"bad\\q\"","\"\\xG0\"","'unfinished","\0","[a","{a: b","[a,,b]","\tbad: x",""]
    for inp in rejected:
        for op in ("yaml.safe_scalar","yaml.safe_sequence","yaml.safe_mapping"):
            add(op,"rejected",f"Отклонение {inp!r}",f"Rejected {inp!r}","yaml_text",inp,"error","invalid_yaml")
    for inp in ("[a,[b]]","[a,{b: c}]","a: b","x","[[[[[a]]]]]","[&x a, *x]","[!!str a]"):
        add("yaml.safe_sequence","nonflat",f"Не плоский массив {inp!r}",f"Nonflat sequence {inp!r}","yaml_text",inp,"error","invalid_yaml")
    for inp in ("a: 1\na: 2","a: 1\n'a': 2","a: 1\n\"\\u0061\": 2","{x: a, x: b}","a: [b]","a: {b: c}","? [a, b]\n: x","<<: x","[a]","x","a: &x b\nb: *x","a: !!str b"):
        add("yaml.safe_mapping","duplicate-or-nonflat",f"Отклонение отображения {inp!r}",f"Rejected mapping {inp!r}","yaml_text",inp,"error","invalid_yaml")
    for inp in ("[a]","a: b","{}","[]","x: y\nx: z"):
        add("yaml.safe_scalar","wrong-node",f"Не скаляр {inp!r}",f"Not scalar {inp!r}","yaml_text",inp,"error","invalid_yaml")


def png_bytes(w,h,depth,color,interlace=0,compression=0,filtering=0):
    chunk=b"IHDR"+struct.pack(">IIBBBBB",w,h,depth,color,compression,filtering,interlace)
    return b"\x89PNG\r\n\x1a\n"+b"\0\0\0\r"+chunk+zlib.crc32(chunk).to_bytes(4,"big")


def gif_bytes(version,w,h,packed,background,aspect):
    return b"GIF"+version.encode("ascii")+struct.pack("<HHBBB",w,h,packed,background,aspect)


def wave_bytes(rate,channels,bits,frames):
    align=channels*bits//8
    data=bytes((0x80 if bits==8 else 0 for _ in range(frames*align)))
    return b"RIFF"+struct.pack("<I",36+len(data)+(len(data)%2))+b"WAVEfmt "+struct.pack("<IHHIIHH",16,1,channels,rate,rate*align,align,bits)+b"data"+struct.pack("<I",len(data))+data+(b"\0" if len(data)%2 else b"")


def media():
    legal={0:(1,2,4,8,16),2:(8,16),3:(1,2,4,8),4:(8,16),6:(8,16)}
    for color,depths in legal.items():
        for depth in depths:
            for interlace in (0,1):
                for w,h in ((1,1),(255,256),(65536,257),(0x7fffffff,1)):
                    raw=png_bytes(w,h,depth,color,interlace)
                    out={"width":w,"height":h,"bit_depth":depth,"color_type":color,"interlace":interlace}
                    add("media.png_ihdr","header-fields",f"PNG {w}×{h}, depth={depth}, color={color}, i={interlace}",f"PNG {w}×{h}, depth={depth}, color={color}, i={interlace}","bytes_hex",raw.hex(),"metadata",out,True)
    bad=[]
    for color in (0,1,2,3,4,5,6,7,255):
        for depth in (0,1,2,4,8,16,24,255):
            if depth not in legal.get(color,()):
                bad.append((f"color={color}, depth={depth}",png_bytes(1,1,depth,color)))
    for w,h in ((0,1),(1,0),(0,0),(0x80000000,1),(1,0x80000000),(0xffffffff,1),(1,0xffffffff)):
        bad.append((f"dimensions {w}×{h}",png_bytes(w,h,8,2)))
    for field,val in (("compression",1),("filtering",1),("interlace",2),("compression",255),("filtering",255),("interlace",255)):
        bad.append((f"{field}={val}",png_bytes(1,1,8,2,**{field:val})))
    base=png_bytes(1,1,8,2)
    for i in (0,1,7,8,15,16,28,29,32):
        bad.append((f"truncated {i}",base[:i]))
    for i in (0,7,11,12,15,16,29,32):
        changed=bytearray(base)
        changed[i]^=1
        bad.append((f"changed byte {i}",bytes(changed)))
    bad.append(("extra byte",base+b"\0"))
    for title,raw in bad:
        if canonical(["media.png_ihdr","bytes_hex",raw.hex()]) not in seen:
            add("media.png_ihdr","invalid-header",f"PNG: {title}",f"PNG: {title}","bytes_hex",raw.hex(),"error","invalid_header",True)
    for version in ("87a","89a"):
        for w,h in ((1,1),(1,65535),(65535,1),(255,256),(256,255),(32768,32767),(65535,65535)):
            for packed,background,aspect in ((0,0,0),(0x80,1,0),(0x87,255,0),(0x91,3,49)):
                raw=gif_bytes(version,w,h,packed,background,aspect)
                entries=2**((packed&7)+1) if packed&128 else 0
                out={"width":w,"height":h,"version":version,"global_entries":entries,"background":background,"aspect":aspect}
                add("media.gif_screen","screen-fields",f"GIF {version} {w}×{h}, palette={entries}, aspect={aspect}",f"GIF {version} {w}×{h}, palette={entries}, aspect={aspect}","bytes_hex",raw.hex(),"metadata",out,True)
    for n in range(8):
        entries=2**(n+1)
        raw=gif_bytes("89a",2,3,0x80|n,entries-1,0)
        out={"width":2,"height":3,"version":"89a","global_entries":entries,"background":entries-1,"aspect":0}
        add("media.gif_screen","palette-boundary",f"Палитра GIF {entries}",f"GIF palette {entries}","bytes_hex",raw.hex(),"metadata",out,True)
        if entries<256:
            bad=gif_bytes("89a",2,3,0x80|n,entries,0)
            add("media.gif_screen","invalid-header",f"Индекс {entries} вне палитры",f"Index {entries} outside palette","bytes_hex",bad.hex(),"error","invalid_header",True)
    base=gif_bytes("89a",1,1,0,0,0)
    for name,raw in [("zero width",gif_bytes("89a",0,1,0,0,0)),("zero height",gif_bytes("89a",1,0,0,0,0)),("version",gif_bytes("90a",1,1,0,0,0)),("signature",b"BAD"+base[3:]),("extra",base+b"\0")]+[(f"truncated {i}",base[:i]) for i in (0,3,5,6,7,9,12)]:
        add("media.gif_screen","invalid-header",f"GIF: {name}",f"GIF: {name}","bytes_hex",raw.hex(),"error","invalid_header")
    for rate in (1,8000,11025,16000,22050,24000,32000,44100,48000,88200,96000,192000):
        for channels in (1,2):
            for bits in (8,16):
                for frames in (0,1,3):
                    raw=wave_bytes(rate,channels,bits,frames)
                    out={"channels":channels,"sample_rate":rate,"bits_per_sample":bits,"frames":frames,"data_bytes":channels*bits//8*frames}
                    add("media.wave_pcm","pcm-boundary",f"PCM {rate} Hz, ch={channels}, bits={bits}, frames={frames}",f"PCM {rate} Hz, ch={channels}, bits={bits}, frames={frames}","bytes_hex",raw.hex(),"metadata",out,True)
    base=wave_bytes(8000,1,8,3)
    alternate=bytearray(base)
    struct.pack_into("<I",alternate,40,4)
    add("media.wave_pcm","padding-boundary","Байт padding как четвёртый отсчёт","Padding byte reinterpreted as fourth sample","bytes_hex",bytes(alternate).hex(),"metadata",{"channels":1,"sample_rate":8000,"bits_per_sample":8,"frames":4,"data_bytes":4},True) if canonical(["media.wave_pcm","bytes_hex",bytes(alternate).hex()]) not in seen else None
    bad=[(f"truncated {i}",base[:i]) for i in (0,3,4,7,8,11,12,15,19,20,35,36,39,43,44,45,46,47)]
    for offset,fmt,values in ((4,"<I",(0,35,0xffffffff)),(16,"<I",(0,15,17,18)),(20,"<H",(0,2,3,65535)),(22,"<H",(0,3,65535)),(24,"<I",(0,192001,0xffffffff)),(28,"<I",(0,7999,8001,0xffffffff)),(32,"<H",(0,2,65535)),(34,"<H",(0,7,12,24,32)),(40,"<I",(0,1,2,0xffffffff))):
        for val in values:
            raw=bytearray(base)
            struct.pack_into(fmt,raw,offset,val)
            bad.append((f"offset {offset}={val}",bytes(raw)))
    for offset in (0,8,12,36,47):
        raw=bytearray(base)
        raw[offset]^=1
        bad.append((f"mutated byte {offset}",bytes(raw)))
    bad.append(("extra",base+b"\0"))
    for title,raw in bad:
        if canonical(["media.wave_pcm","bytes_hex",raw.hex()]) not in seen:
            add("media.wave_pcm","invalid-header",f"WAVE: {title}",f"WAVE: {title}","bytes_hex",raw.hex(),"error","invalid_header",True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    utf32()
    files()
    xml_cases()
    yaml_cases()
    media()
    old=[c for c in load_cases() if c["schema_version"] in {"0.1.0","0.2.0"}]
    errors=validate_cases(old+cases)
    if errors:
        print("\n".join(errors),file=sys.stderr)
        return 1
    for cat in sorted(counters):
        subset=[c for c in cases if c["category"]==cat]
        paths=set()
        for start in range(0,len(subset),50):
            path=ROOT/"data"/cat/f"v030-{start//50+1:03d}.jsonl"
            paths.add(path)
            content="".join(canonical(c)+"\n" for c in subset[start:start+50])
            if args.write:
                path.parent.mkdir(parents=True,exist_ok=True)
                if path.exists() and path.read_text(encoding="utf-8")!=content:
                    raise SystemExit(f"Refusing overwrite: {path}")
                path.write_text(content,encoding="utf-8",newline="\n")
            elif not path.exists() or path.read_text(encoding="utf-8")!=content:
                raise SystemExit(f"Shard differs: {path}")
        if set((ROOT/"data"/cat).glob("v030-*.jsonl"))!=paths:
            raise SystemExit(f"Unexpected shard: {cat}")
    print(f"Verified files/formats: {len(cases)}; {dict(counters)}; total={len(old)+len(cases)}")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
