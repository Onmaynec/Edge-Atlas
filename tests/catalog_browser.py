import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser")
    parser.add_argument("--catalog",type=Path,default=Path("dist/catalog"))
    args=parser.parse_args()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=args.browser,headless=True,args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":1280,"height":850})
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto((args.catalog/"index.html").resolve().as_uri())
        assert page.locator("#rows .row").count()==24
        assert page.locator("#total").inner_text().replace("\u00a0","").replace(" ","")=="30068"
        page.locator("#category").select_option("ENC")
        page.locator("#operation").select_option("encoding.utf8_decode")
        page.locator("#query").fill("EA-ENC-000001")
        assert page.locator("#rows .row").count()==1
        page.locator("#rows .row").click()
        assert page.locator("#details").is_visible()
        assert "EA-ENC-000001" in page.locator("#detail-title").inner_text()
        assert '"00"' in page.locator("#detail-input").inner_text()
        assert page.url.endswith("#EA-ENC-000001")
        page.reload()
        assert page.locator("#details").is_visible()
        page.locator("#language").click()
        assert page.locator("html").get_attribute("lang")=="en"
        assert "Single byte" in page.locator("#detail-title").inner_text()
        page.locator("#close").click()
        assert not page.locator("#details").is_visible()
        page.locator("#reset").click()
        page.locator("#category").select_option("MED")
        page.locator("#operation").select_option("media.png_ihdr")
        page.locator("#rows .row").first.click()
        assert "sha256" in page.locator("#detail-meta").inner_text()
        page.locator("#close").click()
        page.locator("#reset").click()
        page.locator("#category").select_option("DB")
        page.locator("#introduced").select_option("0.4.0")
        page.locator("#operation").select_option("sql.compare")
        page.locator("#rows .row").first.click()
        assert "SELECT" in page.locator("#detail-sql").inner_text()
        assert "SQLite 3" in page.locator("#detail-meta").inner_text()
        page.locator("#reference").select_option("sqlite-types")
        with page.expect_download() as info:
            page.locator("#export-selection").click()
        rows=[json.loads(line) for line in Path(info.value.path()).read_text(encoding="utf-8").splitlines()]
        assert len(rows)==784 and all(c["operation"]=="sql.compare" for c in rows)
        page.locator("#close").click()
        page.locator("#reset").click()
        page.locator("#introduced").select_option("0.6.0")
        page.locator("#operation").select_option("encoding.base64_decode")
        assert page.locator("#rows .row").count()>0
        page.locator("#reset").click()
        page.locator("#introduced").select_option("0.7.0")
        page.locator("#operation").select_option("date.gregorian")
        assert page.locator("#rows .row").count()>0
        page.locator("#reset").click()
        page.locator("#query").fill("not-a-real-atlas-query")
        assert page.locator("#rows .row").count()==0
        assert page.locator(".empty").is_visible()
        page.locator("#reset").click()
        page.locator("#next").click()
        assert "2 /" in page.locator("#page-number").inner_text()
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert not errors, errors
        browser.close()
    print("Catalog browser smoke: passed")


if __name__=="__main__":
    main()
