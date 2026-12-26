import io, json, logging
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime

import alert

real_collect = alert.collect
alert.os.environ.pop("SINCE", None)  # 서버에서 지난 소식을 올릴 때도 시험은 평소 조건으로
from alert import classify, is_repeat

CASES = [
    ("Spurs' Richarlison joins Trabzonspor, links up with Salah and Fabinho", "Reuters", "official"),
    ("Richarlison departs", "Tottenham Hotspur", "official"),
    ("Gabriel Martinelli leaves Arsenal for Saudi Arabian club Al-Hilal in £60m deal", "The Guardian", "official"),
    ("Richarlison set for Trabzonspor transfer after Tottenham agree deal", "ESPN", "near"),
    ("Chelsea agree deal to sign Honest Ahanor", "Chelsea Football Club", "near"),
    ("Wilfried Gnonto: Leeds United forward hands in transfer request", "Sky Sports", "listed"),
    ("Lucas Bergvall tells Tottenham he wants to leave as three Premier League rivals consider moves", "talkSPORT", "listed"),
    ("Mike Penders signs new Chelsea contract!", "Chelsea Football Club", "article"),
    ("Arsenal may reignite Vinicius Jr interest in January", "Sky Sports", "link"),
    ("Everton striker joins Sunderland", "BBC", None),
    ("Man Utd put chunks of Old Trafford up for sale", "ESPN", None),
    ("Liverpool boosted as 23-year-old favours Anfield", "Liverpool FC", None),
    ("Saka closing in on festive return for Arsenal", "Reuters", None),
    ("Chelsea goalkeeper Mike Penders re-signs until 2033", "ESPN", "article"),
    ("Tottenham join chase for £30m Milan striker Krzysztof Piatek", "BBC", "link"),
    ("Blues and Real Madrid in talks over Courtois but no fee agreed for Chelsea keeper", "Sky Sports", "link"),
    ("Ronaldo has not told me he wants to leave Manchester United, says Ten Hag", "BBC", None),
    ("Tottenham's De Zerbi: Richarlison, Danso, Sarr have asked to leave", "ESPN", "listed"),
    ("Manchester City agree to sell winger to Bayern Munich in deal worth up to £55m", "Sky Sports", "near"),
    ("Newcastle interested in free agent Sergio Ramos", "BBC", "free"),
    ("Chelsea sign free agent goalkeeper", "BBC", "official"),
    ("Alexander-Arnold linked with Liverpool return - Saturday's gossip", "BBC", "article"),
    ("Coventry sign striker Taiwo Awoniyi from Nottingham Forest on loan", "BBC", "article"),
    ("Chelsea Women linked with transfer for striker", "BBC", None),
    ("Chelsea Ball died after police pursuit in Hednesford", "BBC", None),
    ("Allen for Sansom: 1980's bizarre transfer saga", "BBC", None),
    ("Arsenal star hands in transfer request", "Metro.co.uk", None),
    ("Chelsea will sign striker next week", "BBC", "near"),
    ("Arsenal expected to complete deal as Smith will join in January", "BBC", "near"),
    ("Chelsea sign Smith, who will join in January", "BBC", "official"),
    ("Chelsea would sign Smith if City agree", "BBC", "link"),
    ("Smith will not join Arsenal", "BBC", "article"),
    ("Liverpool won't sign Smith in January", "BBC", "article"),
]
for title, source, want in CASES:
    assert classify(title, source) == want, (title, classify(title, source), want)

sent = [{"kind": "near", "title": "Richarlison set for Trabzonspor transfer after Tottenham agree deal"}]
assert is_repeat("near", "Trabzonspor agree fee for Spurs striker Richarlison", "아스널", sent)
assert not is_repeat("official", "Richarlison joins Trabzonspor from Spurs", "아스널", sent)
assert not is_repeat("near", "Real Madrid agree deal for Arsenal defender Saliba", "아스널", sent)
assert is_repeat("official", "Richarlison joins Trabzonspor from Spurs", "아스널", [{"kind": "official", "title": "Richarlison departs"}])
# 기자 글은 같은 선수의 후속 소식도 보내고, 똑같은 글만 막는다
assert not is_repeat("post", "Here we go! Nusa to Arsenal", "아스널", [{"kind": "post", "title": "Arsenal open talks for Antonio Nusa"}])
assert is_repeat("post", "Here we go! Nusa to Arsenal", "아스널", [{"kind": "skip", "title": "Here we go! Nusa to Arsenal"}])

# 연재 이름(DealSheet)만 같은 다른 편은 중복이 아니다
assert not is_repeat("article", "The Transfer DealSheet: Latest for Arsenal", "아스널",
                     [{"kind": "article", "title": "Arsenal January Transfer DealSheet: Latest on Nusa and Saliba"}])

# 팀 이름으로 채널을 나누고, 두 팀이 나오면 두 채널에 모두 보낸다
assert alert.teams_in("Man City agree deal with Spurs for Romero", "BBC") == ["맨시티", "토트넘"]
assert alert.teams_in("Richarlison departs", "Tottenham Hotspur") == ["토트넘"]
assert alert.teams_in("Here we go! Nusa to #AFC", "Fabrizio Romano") == ["아스널"]
assert alert.teams_in("AFC Bournemouth and Newcastle United in talks", "BBC") == []
assert alert.teams_in("Sesko out until late January", "centredevils") == ["맨유"]
assert set(alert.BEAT) <= set(alert.TELEGRAM.values()) | set(alert.BLUESKY.values()) and set(alert.BEAT.values()) <= set(alert.TEAMS)
one = [{"kind": "near", "title": "Man City agree deal with Spurs for Romero", "team": "맨시티"}]
assert is_repeat("near", one[0]["title"], "맨시티", one) and not is_repeat("near", one[0]["title"], "토트넘", one)

# 날짜가 깨진 기사 하나가 같은 피드의 다음 기사를 막지 않는다
logging.disable()  # 일부러 깨뜨린 입력의 경고는 숨김
now = format_datetime(datetime.now(timezone.utc))
feed = ET.fromstring(f"<r><item><title>no date</title></item><item><title>bad</title><pubDate>x</pubDate></item>"
                     f"<item><title>good</title><link>u</link><pubDate>{now}</pubDate></item></r>").findall("item")
alert.fetch = lambda url: feed
assert {i[1] for i in alert.collect(alert.datetime.now(alert.timezone.utc) - alert.timedelta(days=1))} == {"good"}

# 텔레그램 이전 쪽을 못 읽어도 최신 글은 남는다
def fake_page(url):
    if "before=" in url:
        raise OSError("down")
    return ('<div class="tgme_widget_message_wrap"><div data-post="centredevils/9"><div class="tgme_widget_message_text">Sesko out @centredevils</div>'
            '<a href="https://t.me/centredevils/9"><time datetime="2026-12-26T14:00:00+00:00"></a>')
real_open, alert.open_url = alert.open_url, fake_page
assert [p[1:] for p in alert.telegram_posts("centredevils", alert.datetime(2026, 12, 26, tzinfo=alert.timezone.utc))] == [("Sesko out", "centredevils", "https://t.me/centredevils/9")]
alert.open_url = real_open

# 디스코드가 저장을 확인해 준 경우에만 보낸 것으로 본다
urls = []
def fake_open(request, timeout):
    urls.append(request.full_url)
    return io.BytesIO(json.dumps(reply).encode())
alert.urllib.request.urlopen = fake_open
reply = {"id": "7"}
assert alert.post("https://x/hook", {}) == "7" and urls == ["https://x/hook?wait=true"]
reply = {}
try:
    alert.post("https://x/hook", {})
    raise SystemExit("저장 확인이 없는데 성공으로 처리함")
except KeyError:
    pass

# 지난 소식을 찾을 때 날짜 사이에 빈틈이 없고, 평소에는 하루치만 찾는다
real_fetch, asked = alert.fetch, []
alert.fetch = lambda url: asked.append(alert.urllib.parse.unquote_plus(url)) or []
alert.time.sleep = lambda seconds: None
now = datetime.now(timezone.utc)
real_collect(now - alert.timedelta(days=1))
assert not any("after:" in url for url in asked)
asked.clear()
real_collect(now - alert.timedelta(hours=24, minutes=30), daily=True)
assert any(f"after:{(now - alert.timedelta(days=1)).date()} " in url for url in asked)
asked.clear()
real_collect(now - alert.timedelta(days=4), daily=True)
for back in range(4, 0, -1):
    day = (now - alert.timedelta(days=back)).date()
    assert any(f"after:{day} before:{day + alert.timedelta(days=1)}" in url for url in asked), day
alert.fetch = real_fetch

# 한 채널만 실패하면 다음 실행에서 그 채널에만 다시 보낸다
import tempfile
from pathlib import Path
alert.STATE = Path(tempfile.mkdtemp()) / "seen.json"
alert.os.environ["WEBHOOKS_JSON"] = json.dumps({team: team for team in alert.TEAMS})
alert.collect = lambda cutoff, daily: [(datetime.now(timezone.utc), one[0]["title"], "BBC", "https://x")]
alert.collect_posts = lambda days: []
alert.read_article = lambda source, link: (link, "")
alert.summarize = lambda *a: {"send": True, "interview": False, "title": "t", "summary": ["s"]}
got, broken = [], {"토트넘"}
def fake_post(url, payload, thread=None):
    if url in broken:
        raise RuntimeError("down")
    got.append(url if thread is None else (url, thread))
alert.post = fake_post
try:
    alert.main(False)
    raise SystemExit("전송 실패를 알리지 않음")
except RuntimeError:
    pass
broken = set()
alert.main(False)
alert.main(False)
assert got == ["맨시티", "토트넘"], got

# 인터뷰는 스레드가 있는 구단만 그 스레드로 보낸다
alert.STATE.unlink()
got.clear()
alert.INTERVIEWS = {"맨시티": "9"}
alert.summarize = lambda *a: {"send": True, "interview": True, "title": "t", "summary": ["s"]}
alert.main(False)
assert got == [("맨시티", "9"), "토트넘"], got

# 기사와 기자 글은 날짜순으로 섞어 보낸다
alert.STATE.unlink()
got.clear()
hour = alert.timedelta(hours=1)
alert.collect = lambda cutoff, daily: [(now - 3 * hour, "Arsenal sign Kane", "BBC", "https://x"), (now - hour, "Chelsea sign Mbappe", "BBC", "https://x")]
alert.collect_posts = lambda cutoff: [(now - 2 * hour, "Sesko out", "centredevils", "https://x")]
alert.INTERVIEWS = {}
alert.main(False)
assert got == ["아스널", "맨유", "첼시"], got

# 지난 소식을 올리다가 빠진 것이 있으면 실패로 알린다
alert.os.environ["SINCE"] = "2026-12-20"
alert.PROBLEMS.clear()
alert.main(False)
alert.PROBLEMS.append("x")
try:
    alert.main(False)
    raise SystemExit("빠진 소식을 알리지 않음")
except RuntimeError:
    del alert.os.environ["SINCE"]

# 검색어는 짧아야 구글이 날짜 조건까지 지킨다
assert all(len(q) < 250 for q in alert.SEARCHES)

# 설치 전에 복사돼 있던 주소는 무시하지만, 다른 것을 복사한 뒤 다시 복사하면 받는다
a, b = "https://discord.com/api/webhooks/1/a", "https://discord.com/api/webhooks/2/b"
copies = iter([a, a, "memo", a])
alert.clipboard, alert.time.sleep = lambda: next(copies), lambda s: None
assert alert.wait_for_copy([], a) == a and next(copies, None) is None
copies = iter([a, b])
assert alert.wait_for_copy([a], None) == b
print("ok")
