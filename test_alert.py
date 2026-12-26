import io, json, logging
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime

import alert

real_collect = alert.collect
alert.os.environ.pop("SINCE", None)  # 서버에서 지난 소식을 올릴 때도 시험은 평소 조건으로
from alert import classify, is_repeat, similar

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
assert similar("near", "Trabzonspor agree fee for Spurs striker Richarlison", "아스널", sent)
assert not similar("official", "Richarlison joins Trabzonspor from Spurs", "아스널", sent)
assert not similar("near", "Real Madrid agree deal for Arsenal defender Saliba", "아스널", sent)
assert similar("official", "Richarlison joins Trabzonspor from Spurs", "아스널", [{"kind": "official", "title": "Richarlison departs"}])
# 기자 글은 같은 선수의 후속 소식도 보내고, 똑같은 글만 막는다
assert not similar("post", "Here we go! Nusa to Arsenal", "아스널", [{"kind": "post", "title": "Arsenal open talks for Antonio Nusa"}])
assert is_repeat("Here we go! Nusa to Arsenal", "아스널", [{"kind": "skip", "title": "Here we go! Nusa to Arsenal"}])

# 연재 이름(DealSheet)만 같은 다른 편은 중복이 아니다
assert not similar("article", "The Transfer DealSheet: Latest for Arsenal", "아스널",
                   [{"kind": "article", "title": "Arsenal January Transfer DealSheet: Latest on Nusa and Saliba"}])

# 팀 이름으로 채널을 나누고, 두 팀이 나오면 두 채널에 모두 보낸다
assert alert.teams_in("Man City agree deal with Spurs for Romero", "BBC") == ["맨시티", "토트넘"]
assert alert.teams_in("Richarlison departs", "Tottenham Hotspur") == ["토트넘"]
assert alert.teams_in("Here we go! Nusa to #AFC", "Fabrizio Romano") == ["아스널"]
assert alert.teams_in("AFC Bournemouth and Newcastle United in talks", "BBC") == []
assert alert.teams_in("Sesko out until late January", "centredevils") == ["맨유"]
assert set(alert.BEAT) <= set(alert.TELEGRAM.values()) | set(alert.BLUESKY.values()) and set(alert.BEAT.values()) <= set(alert.TEAMS)
one = [{"kind": "near", "title": "Man City agree deal with Spurs for Romero", "team": "맨시티"}]
assert is_repeat(one[0]["title"], "맨시티", one) and not is_repeat(one[0]["title"], "토트넘", one)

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
alert.summarize = lambda *a: {"send": True, "repeat": [], "interview": False, "title": "t", "summary": ["s"]}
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
assert all(h["when"] and h["link"] and h["ko"] == "t s" for h in json.loads(alert.STATE.read_text(encoding="utf-8")))
alert.main(False)
assert got == ["맨시티", "토트넘"], got

# 인터뷰는 스레드가 있는 구단만 그 스레드로 보낸다
alert.STATE.unlink()
got.clear()
alert.INTERVIEWS = {"맨시티": "9"}
alert.summarize = lambda *a: {"send": True, "repeat": [], "interview": True, "title": "t", "summary": ["s"]}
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

# 이름이 겹쳐도 버리지 않고 요약 단계의 판단을 따르며, 같은 소식이면 비슷한 글을 받은 채널에만 보내지 않는다
def sent_before(repeat, **past):
    """채널마다 비슷한 소식(past)을 보낸 상태에서 새 기사가 왔을 때 전송된 채널과 비교에 쓴 제목"""
    alert.STATE.write_text(json.dumps([{"kind": "near", "title": title, "team": team, "at": now.isoformat()} for team, title in past.items()]), encoding="utf-8")
    got.clear()
    asked = []
    def judge(*a):
        asked.append(a[4])
        if repeat is None:
            raise RuntimeError("down")
        return {"send": True, "repeat": repeat, "interview": False, "title": "t", "summary": ["s"]}
    alert.summarize = judge
    alert.main(False)
    first = list(got)
    alert.main(False)
    return first, got[len(first):], asked
alert.collect = lambda cutoff, daily: [(now, one[0]["title"], "BBC", "https://x")]
alert.collect_posts = lambda cutoff: []
city, spurs = "Man City agree Romero fee", "Spurs agree Romero loan"
assert sent_before([], 맨시티=city) == (["맨시티", "토트넘"], [], [[city]])
assert sent_before([1], 맨시티=city) == (["토트넘"], [], [[city]])
assert sent_before(None, 맨시티=city) == (["토트넘"], [], [[city], [city]])  # 판단하지 못한 채널만 다시 시도
# 두 채널에 서로 다른 비슷한 소식이 있으면, 같은 소식을 받은 채널에서만 뺀다
assert sent_before([1], 맨시티=city, 토트넘=spurs) == (["토트넘"], [], [[city, spurs]])
assert sent_before([2], 맨시티=city, 토트넘=spurs) == (["맨시티"], [], [[city, spurs]])
assert sent_before([1, 2], 맨시티=city, 토트넘=spurs) == ([], [], [[city, spurs]])
assert sent_before([0, 9], 맨시티=city, 토트넘=spurs) == (["맨시티", "토트넘"], [], [[city, spurs]])  # 없는 번호는 무시
alert.summarize = lambda *a: {"send": True, "repeat": [], "interview": False, "title": "t", "summary": ["s"]}

# 긴 기사 제목도 끝까지 넘겨야 뒷부분의 새 소식을 알아본다
long = one[0]["title"] + " after weeks of talks over the fee, the wages and the length of the contract" + " as Rodrygo joins too"
alert.collect = lambda cutoff, daily: [(now, long, "BBC", "https://x")]
alert.STATE.unlink()
seen_titles = []
alert.summarize = lambda *a: seen_titles.append(a[1]) or {"send": True, "repeat": [], "interview": False, "title": "t", "summary": ["s"]}
alert.main(False)
assert len(long) > 100 and seen_titles == [long], seen_titles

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

# 최근 7일 정리: 보낸 날이 아닌 기사 날짜로 고르고, 날짜순으로 넘긴다
utc = lambda *a: datetime(*a, tzinfo=timezone.utc)
end = utc(2026, 12, 28, 7).astimezone(timezone(alert.timedelta(hours=9)))
week = [{"kind": "near", "title": title, "team": team, "at": utc(2026, 12, 27).isoformat(), "when": when.isoformat(), "link": f"https://{title}"} for title, team, when in [
    ("late", "첼시", utc(2026, 12, 26)), ("early", "첼시", utc(2026, 12, 21, 7)), ("old", "첼시", utc(2026, 12, 21, 6)), ("other", "맨유", utc(2026, 12, 25))]]
texts = []
alert.ask = lambda text, *a: texts.append(text) or {"items": [{"section": "영입설", "text": "나", "source": 9}, {"section": "영입", "text": "가", "source": 1}]}
body = alert.weekly("첼시", end, week)["embeds"][0]["description"]
assert body == "**✅ 영입**\n• 가 ([근거](https://early))\n\n**👀 영입 링크**\n• 나", body
assert texts[0].endswith("\n\n1. 2026-12-21 16:00 [🔥 거의 오피셜] early\n2. 2026-12-26 09:00 [🔥 거의 오피셜] late"), texts[0]
assert "없습니다" in alert.weekly("토트넘", end, week)["embeds"][0]["description"] and len(texts) == 1
# 글자 제한을 넘으면 가장 긴 링크부터 빼고, 소식은 하나도 빠뜨리지 않는다
alert.ask = lambda *a: {"items": [{"section": "영입", "text": f"긴{n}" + "가" * 300, "source": 1} for n in range(14)] + [{"section": "이탈", "text": "끝", "source": 2}]}
wordy = [{**week[1], "link": "https://" + "a" * 5000}, {**week[0], "link": "https://short"}]
body = alert.weekly("첼시", end, wordy)["embeds"][0]["description"]
assert len(body) <= 4096 and all(f"긴{n}가" in body for n in range(14)) and body.endswith("• 끝 ([근거](https://short))") and "aaa" not in body, body

# 버튼은 디스코드가 봇에게 요구하는 이름 형식으로 보낸다
requests, plain_open = [], alert.urllib.request.urlopen
alert.urllib.request.urlopen = lambda request, timeout: requests.append(request) or io.BytesIO()
alert.os.environ["DISCORD_BOT_TOKEN"] = "t"
alert.button("5")
assert requests[0].full_url.endswith("/channels/5/messages") and requests[0].get_header("User-agent").startswith("DiscordBot (")
alert.urllib.request.urlopen = plain_open

# 한 팀은 정리가, 한 팀은 전송이 실패해도 나머지 팀과 다음에 누를 버튼은 올라가고, 실행은 실패로 끝난다
alert.STATE.write_text("[]", encoding="utf-8")
real_weekly, real_post, order = alert.weekly, alert.post, []
def one_down(team, end, history):
    if team == "첼시":
        raise RuntimeError("down")
    return {"content": team}
def post_down(url, payload):
    if payload["content"] == "리버풀":
        raise RuntimeError("down")
    order.append(payload["content"])
alert.weekly, alert.post = one_down, post_down
alert.open_url, alert.button = lambda url: '{"channel_id": "5"}', order.append
alert.os.environ["WEEKLY_HOOK"] = "x"
try:
    alert.digest()
    raise SystemExit("정리 실패를 알리지 않음")
except RuntimeError as e:
    assert "첼시" in str(e) and "리버풀" in str(e)
assert "첼시 정리에 실패" in order.pop(1) and order == ["아스널", "맨시티", "맨유", "토트넘", "5"], order
alert.weekly, alert.post, alert.open_url = real_weekly, real_post, real_open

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
