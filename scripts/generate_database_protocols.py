import argparse
import collections
import itertools
import re
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from edgeatlas.model import ROOT, OPERATIONS, canonical, load_cases, validate_cases, byte_facts
from edgeatlas.reference import typed

VERSION="0.4.0"
cases=[]
old=[c for c in load_cases() if c["introduced_in"] in {"0.1.0","0.2.0","0.3.0"}]
base=collections.Counter(c["category"] for c in old)
counts=collections.Counter()
seen={canonical([c["operation"],c["input"]["kind"],c["input"]["value"]]) for c in old}
descriptions={
    "sql.affinity":("SQLite: NUMERIC, TEXT и BLOB affinity одного параметра.","SQLite: NUMERIC, TEXT and BLOB affinity of one parameter."),
    "net.chunked_body":("Только chunked-тело HTTP/1.1: без extensions и trailers.","Only HTTP/1.1 chunked body, without extensions or trailers."),
    "sql.compare":("SQLite: сравнение значений без affinity столбца, =, IS и <.","SQLite: parameter comparison without column affinity, =, IS and <."),
    "sql.nocase":("SQLite NOCASE: регистр только ASCII; = и <.","SQLite NOCASE: ASCII case folding only; = and <."),
    "sql.logic":("SQLite: AND, OR и NOT, включая NULL.","SQLite: AND, OR and NOT including NULL."),
    "sql.cast_integer":("SQLite CAST AS INTEGER, результат десятичной строкой.","SQLite CAST AS INTEGER, result as a decimal string."),
    "sql.aggregate":("SQLite: count(*), count(v), sum, min, max трёх значений.","SQLite: count(*), count(v), sum, min, max of three values."),
    "sql.unique":("SQLite: два INSERT в таблицу UNIQUE без affinity.","SQLite: two inserts into a UNIQUE table without affinity."),
    "sql.not_null":("SQLite: INSERT в столбец NOT NULL.","SQLite: insert into a NOT NULL column."),
    "sql.check":("SQLite: CHECK(v >= 0), NULL не нарушает CHECK.","SQLite: CHECK(v >= 0), NULL does not violate CHECK."),
    "sql.foreign_key":("SQLite: внешний ключ включён, один родитель и один ребёнок.","SQLite: foreign keys enabled, one parent and one child."),
    "sql.transaction":("SQLite: две вставки, вторая внутри COMMIT или ROLLBACK.","SQLite: two inserts, second inside COMMIT or ROLLBACK."),
    "sql.left_join":("SQLite: LEFT JOIN двух однострочных наборов по равенству.","SQLite: LEFT JOIN of two single-row sets by equality."),
    "sql.in_list":("SQLite: IN и NOT IN с двумя элементами, включая NULL.","SQLite: IN and NOT IN against two items, including NULL."),
    "net.method":("Синтаксис HTTP method token, не регистрация метода.","HTTP method token syntax, not method registration."),
    "net.field_name":("Синтаксис имени поля HTTP.","HTTP field-name syntax."),
    "net.status":("Три ASCII-цифры, диапазон 100–599; не реестр статусов.","Three ASCII digits, range 100–599; not a status registry."),
    "net.port":("Каноническая десятичная запись 0–65535 без ведущих нулей.","Canonical decimal 0–65535 without leading zeroes."),
    "net.ipv4":("Четыре десятичных октета IPv4 без ведущих нулей.","Four decimal IPv4 octets without leading zeroes."),
    "net.ipv6":("Шестнадцатеричный IPv6 без zone ID, каноническое сжатие.","Hexadecimal IPv6 without zone ID, canonical compression."),
    "net.percent_encode":("Незарезервированные байты без изменений, прочие в %HH.","Unreserved octets unchanged, others as %HH."),
    "net.percent_decode":("Изолированный компонент: unreserved и %HH; сырые байты.","Isolated component: unreserved and %HH; raw bytes."),
    "net.hostname":("ASCII DNS-подобные labels, без резолвинга и IDNA.","ASCII DNS-like labels, no resolution or IDNA."),
    "net.media_type":("Тип/подтип без параметров, два HTTP token.","Type/subtype without parameters, two HTTP tokens."),
    "net.cookie_pair":("Одна некавыченная cookie-пара, без атрибутов.","One unquoted cookie pair, no attributes."),
    "net.http1_request":("Строгий ограниченный HTTP/1.1 request, один Host, явная длина.","Strict restricted HTTP/1.1 request, one Host, explicit length."),
    "net.http1_response":("Строгий ограниченный HTTP/1.1 response, явная длина.","Strict restricted HTTP/1.1 response, explicit length."),
    "net.http_uri":("Ограниченный абсолютный HTTP(S) URI: ASCII, без userinfo.","Restricted absolute HTTP(S) URI: ASCII, no userinfo."),
    "date.gregorian":("Григорианская дата: високосность по циклу 400 лет.","Gregorian date: leap years across a 400-year cycle."),
    "number.int64_fits":("Граница знакового 64-битного целого.","Signed 64-bit integer boundary."),
    "number.uint64_fits":("Граница беззнакового 64-битного целого.","Unsigned 64-bit integer boundary."),
    "number.safe_integer":("Граница безопасного целого JavaScript.","JavaScript safe integer boundary."),
    "json.unique_keys":("Повторные ключи после декодирования JSON escape.","Duplicate keys after decoding JSON escapes."),
}


def add(op,tag,kind,x,out_kind,y,ru=None,en=None):
    key=canonical([op,kind,x])
    if key in seen:
        return
    seen.add(key)
    meta=OPERATIONS[op]
    cat=meta["category"]
    counts[cat]+=1
    desc=descriptions[op]
    label=repr(x)
    if len(label)>90:
        label=label[:87]+"..."
    c={"id":f"EA-{cat}-{base[cat]+counts[cat]:06d}","revision":1,"schema_version":VERSION,
       "category":cat,"subcategory":op.split(".")[1],"tags":[tag],
       "title":{"ru":ru or f"{desc[0].split(':')[0]}: {label}","en":en or f"{op}: {label}"},
       "description":{"ru":desc[0],"en":desc[1]},
       "input":typed(kind,x),"operation":op,
       "expectations":[{"scope":meta["scope"],"profile":meta["profile"],"reference":meta["reference"],"assertion":"equals","value":typed(out_kind,y)}],
       "provenance":{"kind":"original","method":"derived-fixture","reference":meta["reference"]},"license":"CC0-1.0",
       "verification":{"status":"verified","method":"explicit-expected-reference-check","runtime":"CPython 3.12 / Unicode 15.0.0"},
       "status":"active","risk":"ordinary","introduced_in":VERSION}
    facts=byte_facts(c)
    if facts:
        c["byte_facts"]=facts
    cases.append(c)


def sql(op,args,row):
    add("sql."+op,"sqlite","sql_args",list(args),"error" if row=="constraint" else "sql_rows",row if row=="constraint" else [row])


def rank(x):
    return 0 if x is None else 1 if isinstance(x,int) else 2


def eq(a,b):
    return None if a is None or b is None else int(type(a)==type(b) and a==b)


def lt(a,b):
    if a is None or b is None:
        return None
    return int(rank(a)<rank(b) if rank(a)!=rank(b) else a<b)


def fold(s):
    return s.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ","abcdefghijklmnopqrstuvwxyz"))


def database():
    vals=[None,-9007199254740991,-2147483649,-2147483648,-2,-1,0,1,2,2147483647,2147483648,9007199254740991,"","0","00","1","-1","1.0","A","a","é","e\u0301","李","😀"," 1","1 ","\0","a\0b"]
    for a,b in itertools.product(vals,repeat=2):
        sql("compare",[a,b],[eq(a,b),int((a is None and b is None) or eq(a,b)==1),lt(a,b)])
    words=["","a","A","az","AZ","aZ","Z","z","é","É","e\u0301","ß","SS","İ","i","李","😀","a "," a"]
    for a,b in itertools.product(words,repeat=2):
        sql("nocase",[a,b],[int(fold(a)==fold(b)),int(fold(a)<fold(b))])
    truth=[None,-2,-1,0,1,2,9007199254740991]
    for a,b in itertools.product(truth,repeat=2):
        x=None if a is None else int(bool(a));y=None if b is None else int(bool(b))
        sql("logic",[a,b],[0 if 0 in (x,y) else None if None in (x,y) else 1,1 if 1 in (x,y) else None if None in (x,y) else 0,None if x is None else 1-x])
    texts=[""," ","\t","x","0xFF","-","+",".5","-.5","1e3","1.9","-1.9","  +42junk","\n-42","１２","١٢","9223372036854775808","-9223372036854775809","9"*100,"-"+"9"*100,"\0"+"123","12\0"+"34"]
    for n in (-2**63,-2**31,-1,0,1,2**31-1,2**63-1):
        for d in (-1,0,1):
            for form in (str(n+d),f"  {n+d}tail",f"{n+d}.9"):
                texts.append(form)
    for x in texts:
        m=re.match(r"^[ \t\r\n\v\f]*([+-]?[0-9]+)",x)
        n=int(m[1]) if m else 0
        sql("cast_integer",[x],[str(max(-2**63,min(2**63-1,n)))])
    for args in itertools.product([None,-7,-1,0,1,7],repeat=3):
        live=[x for x in args if x is not None]
        sql("aggregate",args,[3,len(live),sum(live) if live else None,min(live) if live else None,max(live) if live else None])
    small=[None,-1,0,1,2,"","0","1","A","a","é"]
    for a,b in itertools.product(small,repeat=2):
        sql("unique",[a,b],"constraint" if eq(a,b)==1 else [2])
        sql("left_join",[a,b],[a,b if eq(a,b)==1 else None])
    for x in vals:
        sql("not_null",[x],"constraint" if x is None else [1])
        sql("check",[x],"constraint" if isinstance(x,int) and x<0 else [1])
    for a,b in itertools.product([-2,-1,0,1,2,2147483647],[None,-2,-1,0,1,2,2147483647]):
        sql("foreign_key",[a,b],[1] if b is None or a==b else "constraint")
    for a,b,action in itertools.product([None,-10,-1,0,1,10],[None,-10,-1,0,1,10],["commit","rollback"]):
        live=[v for v in ([a,b] if action=="commit" else [a]) if v is not None]
        sql("transaction",[a,b,action],[2 if action=="commit" else 1,sum(live) if live else None])
    for a,b,c in itertools.product([None,-1,0,1,"1"],repeat=3):
        es=[eq(a,b),eq(a,c)]
        x=1 if 1 in es else None if None in es else 0
        sql("in_list",[a,b,c],[x,None if x is None else 1-x])


def net(op,kind,value,expected,out_kind="boolean",tag="syntax"):
    add("net."+op,tag,kind,value,out_kind,expected)


def network():
    alphabet="!#$%&'*+-.^_`|~0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    unreserved="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
    for op in ("method","field_name"):
        for i in range(128):
            ch=chr(i)
            net(op,"http_text","x"+ch+"y",ch in alphabet)
        for x,ok in [("",False),("GET",True),("get",True),("M-SEARCH",True),("Content-Length",True),("x_test",True),("x:y",False),("é",False),("😀",False),("GET ",False),(" GET",False)]:
            net(op,"http_text",x,ok)
    for n in list(range(90,111))+list(range(190,205))+list(range(295,306))+list(range(395,406))+list(range(495,506))+list(range(590,611)):
        net("status","http_text",str(n),100<=n<=599)
    for x in ("","0100","+200","200 "," 200","20","2000","２０0","2e2"):
        net("status","http_text",x,False)
    for n in list(range(-3,12))+list(range(65520,65546))+[80,443,1023,1024,49151,49152,99999]:
        net("port","text",str(n),0<=n<=65535)
    for x in ("","00","080","+80","80 "," 80","8.0","8e1","８０"):
        net("port","text",x,False)
    for pos,n in itertools.product(range(4),[-1,0,1,9,10,99,100,127,128,254,255,256,257,999,1000,"00","01","001","+1"," 1","1 ","０"]):
        parts=["192","0","2","1"];parts[pos]=str(n)
        net("ipv4","ip_text",".".join(parts),isinstance(n,int) and 0<=n<=255)
    for x in ("","127.1","1.2.3","1.2.3.4.5","0x7f.0.0.1","1..2.3","1.2.3.4.","::1"):
        net("ipv4","ip_text",x,False)
    for n in (0,1,2,9,10,15,16,255,256,4095,4096,32767,32768,65534,65535):
        for pos in range(8):
            groups=[0x2001,0xdb8,1,2,3,4,5,6];groups[pos]=n
            inp=":".join(f"{i:04X}" for i in groups)
            out=":".join(f"{i:x}" for i in groups)
            net("ipv6","ip_text",inp,out,"text")
    for x,y in [("::","::"),("0:0:0:0:0:0:0:0","::"),("::1","::1"),("2001:0DB8:0:0:0:0:0:1","2001:db8::1"),("0:0:1:0:0:2:3:4","::1:0:0:2:3:4"),("2001:db8:0:0:0:1:0:0","2001:db8::1:0:0")]:
        net("ipv6","ip_text",x,y,"text")
    for x in ("","1:2:3:4:5:6:7","1:2:3:4:5:6:7:8:9","1::2::3",":::1","1:::","10000::","-1::","::ffff:192.0.2.1","fe80::1%eth0","[::1]","::g","::1 "):
        net("ipv6","ip_text",x,"invalid_ip","error")
    for i in range(256):
        out=chr(i) if chr(i) in unreserved else f"%{i:02X}"
        net("percent_encode","bytes_hex",f"{i:02x}",out,"text","octet")
        net("percent_decode","uri_text",f"%{i:02X}",f"{i:02x}","bytes_hex","octet")
        if f"{i:02x}"!=f"{i:02X}":
            net("percent_decode","uri_text",f"%{i:02x}",f"{i:02x}","bytes_hex","octet")
    for x,y in [("",""),("abc","616263"),("a%20b","612062"),("%F0%9F%98%80","f09f9880"),("%25","25"),("%2520","253230"),("%00%ff","00ff"),("a-._~","612d2e5f7e")]:
        net("percent_decode","uri_text",x,y,"bytes_hex")
    for x in ("%", "%0","%GG","%0g","%u0041","a+b","a/b","a?b","a b","é","😀","\0"):
        net("percent_decode","uri_text",x,"invalid_percent","error")
    for n in (0,1,2,3,61,62,63,64,65,66):
        for x in ("a"*n,"a"*n+".example","a-"+("b"*n),"a"+("b"*n)+"-",("a"*n)+"."):
            valid=bool(x.strip(".") and all(1<=len(p)<=63 and p[0]!="-" and p[-1]!="-" for p in (x[:-1] if x.endswith(".") else x).split(".")))
            net("hostname","text",x,valid)
    for x,ok in [("a.example",True),("A.EXAMPLE.",True),("a..example",False),("-a.example",False),("a-.example",False),("xn--bcher-kva.example",True),("bücher.example",False),("a_b.example",False),("a b.example",False),(".".join(["a"*63]*3+["b"*61]),True),(".".join(["a"*63]*3+["b"*62]),False),("..",False)]:
        net("hostname","text",x,ok)
    types=["text","application","image","audio","video","multipart","x-custom","TEXT"]
    subs=["plain","json","xml","svg+xml","vnd.example+json","octet-stream","x-test","x_test","*", "-"]
    for a,b in itertools.product(types,subs):
        net("media_type","http_text",f"{a}/{b}",True)
    for x in ("text","/plain","text/"," text/plain","text/plain ","text//plain","text/plain;charset=utf-8","text/pl ain","text/é"):
        net("media_type","http_text",x,False)
    for i in range(128):
        net("cookie_pair","http_text","sid=a"+chr(i)+"b",i==33 or 35<=i<=43 or 45<=i<=58 or 60<=i<=91 or 93<=i<=126)
    for x,ok in [("sid=",True),("sid=a=b",True),("=",False),("a b=x",False),("sid=\"x\"",False),("sid=é",False),("sid=a; Secure",False)]:
        net("cookie_pair","http_text",x,ok)
    for scheme,host,path in itertools.product(["http","https"],["example.test","localhost","192.0.2.1","[2001:db8::1]","example.test:443"],["","/","/a%20b","/?q=a+b","/#section","/a/b?x=1&y=2"]):
        net("http_uri","uri_text",f"{scheme}://{host}{path}",True)
    for host in ("","user@example.test","example.test:","example.test:0","example.test:65536","example.test:-1","a..test","-a.test","127.1","192.168.01.1","256.1.1.1","[::g]","[fe80::1%25eth0]","b\u00fccher.test","example.test\\foo"):
        net("http_uri","uri_text","https://"+host+"/",False)
    for path in ("/%","/%GG","/a b","/a\\b","/é","/x#y#z","/{}","/x\n"):
        net("http_uri","uri_text","https://example.test"+path,False)
    for op in ("http1_request","http1_response"):
        request=op.endswith("request")
        start="POST /items HTTP/1.1" if request else "HTTP/1.1 200 OK"
        host=b"Host: example.test\r\n" if request else b""
        for n in (0,1,2,3,7,8,15,16,31,32,63,64):
            for body in (b"a"*n,bytes(range(n))):
                head=start.encode()+b"\r\n"+host+b"Content-Length: "+str(n).encode()+b"\r\n\r\n"
                for variant,ok in ((body,True),(body+b"x",False)):
                    raw=head+variant
                    net(op,"bytes_hex",raw.hex(),{"body_bytes":n,"fields":2 if request else 1,"version":"1.1"} if ok else "invalid_message","metadata" if ok else "error","framing")
        for value in (b"-1",b"+1",b"1, 1",b"1.0",b"1e0",b"",b"99999999999"):
            raw=start.encode()+b"\r\n"+host+b"Content-Length: "+value+b"\r\n\r\na"
            net(op,"bytes_hex",raw.hex(),"invalid_message","error","framing")
        for fields in (b"Transfer-Encoding: chunked\r\n",b"Content-Length: 0\r\ncontent-length: 0\r\n",b"X-Test : a\r\n",b"X-Test: a\x00b\r\n",b"X-Test: a\r\n continuation\r\n"):
            raw=start.encode()+b"\r\n"+host+fields+b"\r\n"
            net(op,"bytes_hex",raw.hex(),"invalid_message","error","framing")
    for raw,expected in [(b"GET / HTTP/1.1\r\nHost: example.test\r\n\r\n",{"body_bytes":0,"fields":1,"version":"1.1"}),(b"GET / HTTP/1.1\r\n\r\n","invalid_message"),(b"GET / HTTP/1.0\r\nHost: example.test\r\n\r\n","invalid_message"),(b"GET /bad%QZ HTTP/1.1\r\nHost: example.test\r\n\r\n","invalid_message")]:
        net("http1_request","bytes_hex",raw.hex(),expected,"metadata" if isinstance(expected,dict) else "error","framing")
    for code in (100,101,103,204,304):
        for suffix,ok in [(b"\r\n",True),(b"Content-Length: 0\r\n\r\n",False),(b"\r\nx",False)]:
            raw=f"HTTP/1.1 {code} Status\r\n".encode()+suffix
            net("http1_response","bytes_hex",raw.hex(),{"body_bytes":0,"fields":0,"version":"1.1"} if ok else "invalid_message","metadata" if ok else "error","framing")


def additional():
    for value in [None,-2147483648,-1,0,1,2147483647,""," ","txt","0xFF","NaN","Inf","１２","1e+","1.2.3","é"]:
        t="null" if value is None else "integer" if isinstance(value,int) else "text"
        text=None if value is None else str(value)
        sql("affinity",[value],[t,text,"null" if value is None else "text",text,t,text])
    for n in (-1000,-100,-10,-1,0,1,10,100,1000):
        for text,expected in [(str(n),str(n)),("  "+str(n)+" ",str(n)),(str(n)+".0",str(n)),(str(n)+"e1",str(n*10)),(("+" if n>=0 else "-")+"0"+str(abs(n)),str(n))]:
            sql("affinity",[text],["integer",expected,"text",text,"text",text])
    for n in (1,2,3,7,8,9,15,16,31,32,63,64):
        for mode in ("single","two","upper","leading"):
            data=bytes(range(n))
            chunks=[data] if mode!="two" or n==1 else [data[:1],data[1:]]
            def length(x):
                return (f"{len(x):X}" if mode=="upper" else "0"+f"{len(x):x}" if mode=="leading" else f"{len(x):x}").encode()
            raw=b"".join(length(x)+b"\r\n"+x+b"\r\n" for x in chunks)+b"0\r\n\r\n"
            net("chunked_body","bytes_hex",raw.hex(),data.hex(),"bytes_hex","framing")
            net("chunked_body","bytes_hex",(raw[:-1]).hex(),"invalid_message","error","framing")
    for x in (b"0\r\n\r\n",b"00\r\n\r\n"):
        net("chunked_body","bytes_hex",x.hex(),"","bytes_hex","framing")
    for x in (b"",b"0\r\n",b"0\r\n\r\nx",b"1\r\na0\r\n\r\n",b"1;ext=1\r\na\r\n0\r\n\r\n",b"0\r\nX-Test: a\r\n\r\n",b"g\r\n",b"-1\r\n",b" 1\r\n",b"100000000\r\n",b"FFFF\r\na"):
        net("chunked_body","bytes_hex",x.hex(),"invalid_message","error","framing")


def existing():
    for year in range(2000,2400):
        add("date.gregorian","leap-cycle","date",f"{year}-02-29","boolean",year%4==0 and (year%100!=0 or year%400==0))
    for op,lo,hi in [("number.int64_fits",-2**63,2**63-1),("number.uint64_fits",0,2**64-1),("number.safe_integer",-2**53+1,2**53-1)]:
        for edge in (lo,hi):
            for d in range(-20,21):
                v=edge+d
                add(op,"boundary","integer",str(v),"boolean",lo<=v<=hi)
    for i in range(32,127):
        char=chr(i)
        if char in ('"',"\\"):
            continue
        x='{"'+char+'":1,"\\u'+f"{i:04x}"+'":2}'
        add("json.unique_keys","escaped-key","json_text",x,"boolean",False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    database();network();existing();additional()
    errors=validate_cases(old+cases)
    if errors:
        print("\n".join(errors),file=sys.stderr)
        return 1
    for cat in sorted(counts):
        subset=[c for c in cases if c["category"]==cat]
        paths=set()
        for start in range(0,len(subset),75):
            path=ROOT/"data"/cat/f"v040-{start//75+1:03d}.jsonl"
            paths.add(path)
            content="".join(canonical(c)+"\n" for c in subset[start:start+75])
            if args.write:
                path.parent.mkdir(parents=True,exist_ok=True)
                if path.exists() and path.read_text(encoding="utf-8")!=content:
                    raise SystemExit(f"Refusing overwrite: {path}")
                path.write_text(content,encoding="utf-8",newline="\n")
            elif not path.exists() or path.read_text(encoding="utf-8")!=content:
                raise SystemExit(f"Shard differs: {path}")
        if set((ROOT/"data"/cat).glob("v040-*.jsonl"))!=paths:
            raise SystemExit(f"Unexpected shard: {cat}")
    print(f"Verified database/protocols: {len(cases)}; {dict(counts)}; total={len(old)+len(cases)}")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
