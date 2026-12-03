"""Reproduce the v0.7 contrast corpus without using the reference evaluator as an oracle."""
import argparse
import binascii
import collections
import itertools
import struct
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from edgeatlas.model import ROOT, OPERATIONS, canonical, load_cases, validate_cases, byte_facts
from edgeatlas.reference import typed

VERSION="0.7.0"
LEGACY={f"0.{i}.0" for i in range(1,7)}
LABELS={
    "calendar-boundary":("Границы дней месяца и високосного года","Month-end and leap-year boundaries"),
    "timestamp-fields":("Допустимость полей времени и смещения","Timestamp field and offset validity"),
    "display-name":("Синтетическое отображаемое имя; не проверка личности","Synthetic display name; not identity validation"),
    "postal-shape":("Форма почтового индекса; не проверка доставки","Postal code shape; not deliverability"),
    "decimal-syntax":("Десятичный разделитель, знак и точность","Decimal separator, sign and scale"),
    "path-component":("Контраст политик имён файлов; без обращения к ФС","Filename policy contrast; no filesystem access"),
    "path-relative":("Контраст относительных путей","Relative path policy contrast"),
    "png-fields":("Минимальный IHDR, границы размеров и сочетания полей","Minimal IHDR, dimension and field combinations"),
    "gif-fields":("Минимальный дескриптор GIF и индекс палитры","Minimal GIF screen descriptor and palette index"),
    "pcm-fields":("Минимальный PCM WAVE, согласованность размеров","Minimal PCM WAVE and size consistency"),
    "unicode-composition":("Стабильные канонические и совместимые формы Unicode","Stable canonical and compatibility Unicode forms"),
    "json-key-contrast":("Повторные ключи после декодирования экранирования","Duplicate keys after escape decoding"),
    "xml-entities":("Безопасный XML: символьные ссылки и текст","Safe XML: character references and text"),
    "ipv4-octets":("Границы десятичных октетов IPv4","IPv4 decimal octet boundaries"),
}

def generate(old):
    seen={canonical([c["operation"],c["input"]["kind"],c["input"]["value"]]) for c in old}
    highest=collections.defaultdict(int)
    for c in old:
        highest[c["category"]]=max(highest[c["category"]],int(c["id"].rsplit("-",1)[1]))
    cases=[]
    def add(op,tag,kind,value,out_kind,expected):
        key=canonical([op,kind,value])
        if key in seen:return
        seen.add(key)
        meta=OPERATIONS[op];cat=meta["category"];highest[cat]+=1
        ru,en=LABELS[tag];label=repr(value)
        if len(label)>85:label=label[:82]+"..."
        case={"id":f"EA-{cat}-{highest[cat]:06d}","revision":1,"schema_version":VERSION,
              "category":cat,"subcategory":op.split(".")[1],"tags":["coverage-expansion",tag],
              "title":{"ru":f"{ru}: {label}","en":f"{en}: {label}"},"description":{"ru":ru,"en":en},
              "input":typed(kind,value),"operation":op,
              "expectations":[{"scope":meta["scope"],"profile":meta["profile"],"reference":meta["reference"],
                               "assertion":"equals","value":typed(out_kind,expected)}],
              "provenance":{"kind":"original","method":"derived-fixture","reference":meta["reference"]},
              "license":"CC0-1.0","verification":{"status":"verified","method":"explicit-expected-reference-check",
                  "runtime":"CPython 3.12 / Unicode 15.0.0"},"status":"active","risk":"ordinary","introduced_in":VERSION}
        facts=byte_facts(case)
        if facts:case["byte_facts"]=facts
        cases.append(case)

    years=[0,1,4,99,100,399,400,1582,1600,1699,1700,1799,1800,1899,1900,1904,1999,2000,2001,2004,
           2099,2100,2399,2400,9996,9999]
    for year,month in itertools.product(years,range(1,13)):
        leap=year%4==0 and (year%100!=0 or year%400==0)
        size=(31,28+leap,31,30,31,30,31,31,30,31,30,31)[month-1]
        for day in (0,1,size-1,size,size+1):
            add("date.gregorian","calendar-boundary","date",f"{year:04}-{month:02}-{day:02}","boolean",year>0 and 1<=day<=size)
    for year,month,day in itertools.product(years,(0,13),(1,31)):
        add("date.gregorian","calendar-boundary","date",f"{year:04}-{month:02}-{day:02}","boolean",False)
    dates=[("0001-01-01",True),("1900-02-29",False),("2000-02-29",True),("2100-02-29",False),("9999-12-31",True)]
    times=[("00:00:00",True),("23:59:59",True),("24:00:00",False),("12:60:00",False),("23:59:60",False),
           ("12:34:56.000",True),("12:34:56.",False)]
    zones=[("Z",True),("+00:00",True),("-00:00",True),("+23:59",True),("-24:00",False),("+01:60",False),("+0100",False),("",False)]
    for (date,d),(time,t),(zone,z) in itertools.product(dates,times,zones):
        add("date.rfc3339_subset","timestamp-fields","timestamp",date+"T"+time+zone,"boolean",d and t and z)

    # Artificial tokens, not a population or a list of real people's names.
    stems=[("A\u0301","Á"),("e\u0301","é"),("И\u0306","Й"),("가","가"),("李","李"),("山","山"),
           ("م","م"),("अ","अ"),("Æ","Æ"),("Ł","Ł"),("😀","😀"),("O’","O’")]
    tails=["-x"," x","’x","·x","x","_x","‑x",""]
    for (raw,nfc),tail,(sep,valid) in itertools.product(stems,tails,[("",True),("\t",False),("\n",False),("\x00",False),
                    ("\u2028",False),("\u2029",False),("\u200d",True),("\u200b",True)]):
        text=raw+sep+tail
        add("name.display_allowed","display-name","text",text,"boolean",valid)
        if valid:add("name.display_nfc","display-name","text",text,"text",nfc+sep+tail)

    # A finite set of shape representatives, including leading zeroes and non-ASCII digits.
    for a,b in itertools.product(["000","001","099","101","500","999","１２３"],["00","01","09","99","０１"]):
        us=a+b
        add("geo.postal_us","postal-shape","text",us,"boolean",a.isascii() and b.isascii())
        for end,valid in [("-0000",True),("-9999",True),("-123",False),(" 1234",False),("-１２３４",False)]:
            add("geo.postal_us","postal-shape","text",us+end,"boolean",valid and us.isascii())
    for a,b in itertools.product(["000","001","099","101","500","999","１２３"],["0000","0001","0999","9999","１２３４"]):
        for sep,valid in [("-",True),(" ",False),("",False),("−",False)]:
            add("geo.postal_jp","postal-shape","text",a+sep+b,"boolean",valid and a.isascii() and b.isascii())
    for a,b in itertools.product(["A0A","Z9Z","I1O","D0F","a0A","Ａ0A"],["0A0","9Z9","0I1","1O0","0a0","０A0"]):
        for sep,valid in [(" ",True),("-",False),("",False),("\u00a0",False)]:
            add("geo.postal_ca","postal-shape","text",a+sep+b,"boolean",valid and a.isascii() and b.isascii() and a==a.upper() and b==b.upper())

    for op,mark in [("locale.decimal_dot","."),("locale.decimal_comma",",")]:
        for raw,tail,sign in itertools.product(["0","00","0001","0010","9","99","999","12345678901234567890"],
                ["","0","00","01","0100","1","999","00000000000000000001"],["","+","-"]):
            text=sign+raw+(mark+tail if tail else "")
            base=str(int(raw));fraction=tail.rstrip("0")
            expected=base+("."+fraction if fraction else "")
            if sign=="-" and expected!="0":expected="-"+expected
            add(op,"decimal-syntax","text",text,"decimal",expected)
            if tail:
                wrong="," if mark=="." else "."
                add(op,"decimal-syntax","text",sign+raw+wrong+tail,"error","invalid_format")
            add(op,"decimal-syntax","text",text+" ","error","invalid_format")

    # Exact UTF-8/UTF-16 length boundaries, special names and forbidden characters.
    for glyph,(u8,u16,portable) in zip(["a","é","界","😀","-","_"],[(1,1,True),(2,1,False),(3,1,False),(4,2,False),(1,1,False),(1,1,True)]):
        for n in sorted({1,2,3,7,31,63,64,65,84,85,86,126,127,128,129,254,255,256,257}):
            for prefix in ("","x"):
                s=prefix+glyph*n
                p=len(prefix)+u8*n<=255
                w=len(prefix)+u16*n<=255
                portable_ok=(portable or glyph=="-" and prefix=="x") and w
                for profile,ok in [("posix",p),("windows",w),("portable",portable_ok)]:
                    add(f"fs.{profile}_component","path-component","path_text",s,"boolean",ok)
    for stem,extension in itertools.product(["CON","NUL","PRN","AUX","COM1","COM9","LPT1","LPT9","COM¹","LPT²","COM0",
                 "COM10","console","auxiliary","con_"],["",".txt",".tar.gz"," ","."]):
        s=stem+extension;reserved=stem in {"CON","NUL","PRN","AUX","COM1","COM9","LPT1","LPT9","COM¹","LPT²"}
        w=not reserved and extension not in {" ","."}
        for profile,ok in [("posix",True),("windows",w),("portable",w and stem.isascii())]:
            add(f"fs.{profile}_component","path-component","path_text",s,"boolean",ok)
    for root,leaf in itertools.product(["x","a-b","é","CON","..","."],["z","a b","a.b","-x","x ","NUL","界",".."]):
        p=root not in {".",".."} and leaf!=".."
        w=p and root!="CON" and leaf not in {"NUL","x "}
        portable=w and root.isascii() and leaf.isascii() and " " not in leaf and not leaf.startswith("-")
        for profile,sep,ok in [("posix","/",p),("windows","\\",w),("portable","/",portable)]:
            add(f"fs.{profile}_relative","path-relative","path_text",root+sep+leaf,"boolean",ok)

    # Construct header bytes; valid metadata comes from the chosen dimensions, not the parser.
    allowed={0:{1,2,4,8,16},2:{8,16},3:{1,2,4,8},4:{8,16},6:{8,16}}
    dimensions=[(0,1),(1,0),(1,1),(1,257),(257,1),(65535,65536),(2147483647,1),(2147483648,1),(1,2147483648)]
    for (w,h),color,depth,interlace in itertools.product(dimensions,(0,2,3,4,6),(1,2,4,8,16),(0,1)):
        body=b"IHDR"+struct.pack(">IIBBBBB",w,h,depth,color,0,0,interlace)
        raw=b"\x89PNG\r\n\x1a\n\0\0\0\r"+body+struct.pack(">I",binascii.crc32(body))
        valid=0<w<2**31 and 0<h<2**31 and depth in allowed[color]
        add("media.png_ihdr","png-fields","bytes_hex",raw.hex(),"metadata" if valid else "error",
            {"width":w,"height":h,"bit_depth":depth,"color_type":color,"interlace":interlace} if valid else "invalid_header")
    for (w,h),version,packed,background in itertools.product([(0,2),(2,0),(1,1),(16,257),(65535,1),(1,65535)],
            ["87a","89a"],[0,128,129,130,135],[0,1,2,3,7,8,255]):
        table=2**((packed&7)+1) if packed&128 else 0
        raw=b"GIF"+version.encode()+struct.pack("<HHBBB",w,h,packed,background,0)
        valid=bool(w and h and (not table or background<table))
        add("media.gif_screen","gif-fields","bytes_hex",raw.hex(),"metadata" if valid else "error",
            {"width":w,"height":h,"version":version,"global_entries":table,"background":background,"aspect":0} if valid else "invalid_header")
    for ch,bits,rate,frames,mode in itertools.product((1,2),(8,16),(1,8000,44100,48000,192000,192001),(0,1,3),("valid","byte-rate","riff-size")):
        align=ch*(bits//8);size=align*frames;payload=bytes(size+(size%2));riff=36+len(payload)+(mode=="riff-size")
        raw=b"RIFF"+struct.pack("<I",riff)+b"WAVEfmt "+struct.pack("<IHHIIHH",16,1,ch,rate,rate*align+(mode=="byte-rate"),align,bits)+b"data"+struct.pack("<I",size)+payload
        valid=mode=="valid" and rate<=192000
        add("media.wave_pcm","pcm-fields","bytes_hex",raw.hex(),"metadata" if valid else "error",
            {"channels":ch,"sample_rate":rate,"bits_per_sample":bits,"frames":frames,"data_bytes":size} if valid else "invalid_header")

    # Known normalization vectors, surrounded by starters that isolate composition.
    forms=[("A\u030a","Å","A\u030a","Å","A\u030a"),("e\u0301","é","e\u0301","é","e\u0301"),
           ("И\u0306","Й","И\u0306","Й","И\u0306"),("가","가","가","가","가"),
           ("\u212b","Å","A\u030a","Å","A\u030a"),("ﬁ","ﬁ","ﬁ","fi","fi"),
           ("①","①","①","1","1"),("Ａ","Ａ","Ａ","A","A"),("\u00a0","\u00a0","\u00a0"," "," "),
           ("a\u0315\u0300","à\u0315","a\u0300\u0315","à\u0315","a\u0300\u0315")]
    for form,left,right in itertools.product(forms,["","[","x:","界:","😀:"],["","]",":x",":界",":😀"]):
        raw,*outputs=form
        for op,expected in zip(("nfc","nfd","nfkc","nfkd"),outputs):
            add("unicode."+op,"unicode-composition","unicode_text",left+raw+right,"unicode_text",left+expected+right)

    for ch,nesting,sep in itertools.product("aAzZ019_é",["flat","nested","array"],["", " ","\n"]):
        raw=f'"{ch}"';escaped=f'"\\u{ord(ch):04x}"'
        for same in (True,False):
            second=escaped if same else '"other"'
            obj="{"+raw+":1,"+sep+second+":2}"
            text={"flat":obj,"nested":'{"o":'+obj+'}',"array":"["+obj+"]"}[nesting]
            add("json.valid","json-key-contrast","json_text",text,"boolean",True)
            add("json.unique_keys","json-key-contrast","json_text",text,"boolean",not same)
    for name,(entity,out),filler in itertools.product(["x","edge","item","r"],[("&amp;","&"),("&lt;","<"),("&gt;",">"),
                 ("&quot;",'"'),("&apos;","'"),("&#65;","A"),("&#x1F600;","😀"),("&#xE9;","é")],["","x","界"]):
        text=f"<{name}>{filler}{entity}{filler}</{name}>"
        add("xml.safe_root","xml-entities","xml_text",text,"text",name)
        add("xml.safe_text","xml-entities","xml_text",text,"text",filler+out+filler)
        bad=text.replace(entity,"&not_declared;")
        add("xml.safe_text","xml-entities","xml_text",bad,"error","invalid_xml")

    octets=["0","1","9","10","99","100","254","255","256","01","001","-1","１２"]
    for a,b,position in itertools.product(octets,octets,range(4)):
        parts=["10","20","30","40"];parts[position]=a;parts[(position+1)%4]=b
        ok=lambda n:n.isascii() and n.isdigit() and str(int(n))==n and int(n)<=255
        add("net.ipv4","ipv4-octets","ip_text",".".join(parts),"boolean",ok(a) and ok(b))
    return cases


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    old=[c for c in load_cases() if c["introduced_in"] in LEGACY]
    cases=generate(old)
    errors=validate_cases(old+cases)
    if errors:raise SystemExit("\n".join(errors))
    expected_paths=set()
    # Moderate shard sizes keep reviews and download requests manageable.
    for category in sorted({c["category"] for c in cases}):
        rows=[c for c in cases if c["category"]==category]
        for offset in range(0,len(rows),150):
            path=ROOT/"data"/category/f"v070-{offset//150+1:03d}.jsonl"
            expected_paths.add(path)
            content="".join(canonical(c)+"\n" for c in rows[offset:offset+150])
            if path.exists():
                if path.read_text(encoding="utf-8")!=content:raise SystemExit(f"Shard differs: {path}")
            elif args.write:path.write_text(content,encoding="utf-8",newline="\n")
            else:raise SystemExit(f"Missing shard: {path}")
    if set((ROOT/"data").glob("*/v070-*.jsonl"))!=expected_paths:raise SystemExit("Unexpected coverage shard")
    print(f"Verified coverage: {len(cases)}; {dict(collections.Counter(c['category'] for c in cases))}; total={len(old)+len(cases)}")


if __name__=="__main__":main()
