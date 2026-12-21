"""Optional actual loopback renderer check using an existing Playwright and Chromium."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from playwright.sync_api import expect,sync_playwright

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from phihabitat.observatory import make_server
from phihabitat.replay import replay


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("chromium",type=Path)
    args=p.parse_args()
    with TemporaryDirectory() as temp, make_server(0,Path(temp)/"case.sqlite",ROOT/"studio/dist") as srv:
        t=Thread(target=srv.serve_forever,daemon=True);t.start()
        local=f"http://127.0.0.1:{srv.server_port}/"
        try:
            with sync_playwright() as engine:
                browser=engine.chromium.launch(executable_path=str(args.chromium.resolve(strict=True)),
                                              headless=True,args=["--disable-dev-shm-usage"])
                page=browser.new_page(viewport={"width":390,"height":844},accept_downloads=True)
                external=[]
                page.on("request",lambda req:external.append(req.url) if not req.url.startswith((local,"blob:"+local)) else None)
                page.goto(local)
                expect(page.get_by_role("heading",name="ΦHabitat Observatory")).to_be_visible()
                page.get_by_label("Fault",exact=True).select_option("blackout")
                page.get_by_label("Severity",exact=True).fill("1")
                with page.expect_response(lambda r:r.url==local+"api/run") as response:
                    page.get_by_role("button",name="Run simulation").click()
                assert response.value.status==200
                expect(page.get_by_role("status")).to_contain_text("nine stations")
                tabs=page.get_by_role("tab")
                assert tabs.count()==9
                tabs.first.focus(); tabs.first.press("End")
                expect(tabs.last).to_have_attribute("aria-selected","true")
                expect(page.get_by_text("UNRESOLVED_CRITICAL_DEFICIT",exact=True).first).to_be_visible()
                assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
                with page.expect_download() as saved:
                    page.get_by_role("button",name="Export exact result bytes").click()
                artifact=saved.value.path()
                result=json.loads(artifact.read_bytes())
                assert result["guardian"]["critical_deficit_ticks"]==13
                assert replay(artifact)["exact_result_match"]
                h=page.request.get(local+"api/history").json()
                assert len(h["history"])==1
                assert h["history"][0]["receipt"]==result["receipt"]
                page.get_by_label("Preview local replay file").set_input_files(str(artifact))
                expect(page.get_by_role("status")).to_contain_text("Nothing ran")
                page.get_by_role("button",name="Run simulation").click()
                expect(page.get_by_role("status")).to_contain_text("Replay returned identical bytes")
                assert len(page.request.get(local+"api/history").json()["history"])==1
                assert not external,external
                browser.close()
        finally:
            srv.shutdown();t.join(3)
    print("PASS: actual loopback digital twin, nine accessible mobile tabs, blackout deficit, exact export/replay, no external traffic.")


if __name__=="__main__":main()
