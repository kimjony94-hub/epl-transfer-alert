import io, json, logging
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime

import alert

real_collect, page_reader = alert.collect, alert.read_article
alert.os.environ.pop("SINCE", None)  # 서버에서 지난 소식을 올릴 때도 시험은 평소 조건으로
from alert import classify, is_repeat, similar

CASES = [
    ("Spurs' Richarlison joins Trabzonspor, links up with Salah and Fabinho", "BBC", "official"),
    ("Richarlison departs", "Tottenham Hotspur", "official"),
    ("Gabriel Martinelli leaves Arsenal for Saudi Arabian club Al-Hilal in £60m deal", "The Guardian", "official"),
    ("Richarlison set for Trabzonspor transfer after Tottenham agree deal", "ESPN", "near"),
    ("Chelsea agree deal to sign Honest Ahanor", "Chelsea Football Club", "near"),
    ("Wilfried Gnonto: Leeds United forward hands in transfer request", "ESPN", "listed"),
    ("Lucas Bergvall tells Tottenham he wants to leave as three Premier League rivals consider moves", "BBC", "listed"),
    ("Mike Penders signs new Chelsea contract!", "Chelsea Football Club", "article"),
    ("Arsenal may reignite Vinicius Jr interest in January", "ESPN", "link"),
    ("Everton striker joins Sunderland", "BBC", None),
    ("Man Utd put chunks of Old Trafford up for sale", "ESPN", None),
    ("Liverpool boosted as 23-year-old favours Anfield", "Liverpool FC", None),
    ("Saka closing in on festive return for Arsenal", "BBC", None),
    ("Chelsea goalkeeper Mike Penders re-signs until 2033", "ESPN", "article"),
    ("Tottenham join chase for £30m Milan striker Krzysztof Piatek", "BBC", "link"),
    ("Blues and Real Madrid in talks over Courtois but no fee agreed for Chelsea keeper", "ESPN", "link"),
    ("Ronaldo has not told me he wants to leave Manchester United, says Ten Hag", "BBC", None),
    ("Tottenham's De Zerbi: Richarlison, Danso, Sarr have asked to leave", "ESPN", "listed"),
    ("Manchester City agree to sell winger to Bayern Munich in deal worth up to £55m", "ESPN", "near"),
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

# 다루지 않기로 한 매체는 직접 받지도, 전달 계정을 거쳐 받지도 않는다
assert classify("Arsenal may reignite Vinicius Jr interest in January", "Sky Sports") is None and not any("skysports" in q for q in alert.SEARCHES)

# 전달 계정의 글에서 원출처로 적힌 등급표 기자를 찾는다. 악센트가 있는 실제 표기도 알아본다
assert alert.credited("Man Utd ask for Mateta [@sistoney67]") == ["simon stone"] and alert.credited("Both [@MailSport, @David_Ornstein]") == ["david ornstein"]
assert all(alert.credited(text) == [] for text in ("Rashford [@MailSport, @NathSalt1]", "Poch (sky)", "Nani [@BBCSport]", "Sesko (ankle) is ready (75m)", "no source"))
assert all(alert.credited(f"[{name}]") == [alert.plain(name)] for level, name in alert.REPORTERS.values())
real_posts, alert.bluesky_posts = (alert.telegram_posts, alert.bluesky_posts), lambda handle: []
alert.telegram_posts = lambda channel, cutoff: [(datetime.now(timezone.utc), text, "centredevils", "u") for text in ("a [@sistoney67]", "b [sky]", "c")] if channel == "centredevils" else []
assert [p[1:] for p in alert.collect_posts(datetime.now(timezone.utc) - alert.timedelta(days=1))] == [
    ("a [@sistoney67]", "centredevils", "u", ["simon stone"]), ("b [sky]", "centredevils", "u", []), ("c", "centredevils", "u", [])]
# 중간에 잘못된 글이 있어도 그 앞까지 읽은 글은 받는다
def half(channel, cutoff):
    yield datetime.now(timezone.utc), "a", "centredevils", "u"
    raise KeyError("createdAt")
alert.telegram_posts = half
assert [p[1] for p in alert.collect_posts(datetime.now(timezone.utc) - alert.timedelta(days=1))] == ["a"] * len(alert.TELEGRAM)
alert.telegram_posts, alert.bluesky_posts = real_posts
# 시간대가 없는 날짜가 섞여도 멈추지 않는다 (블루스카이, 텔레그램, 기사 목록)
bare = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
def no_zone(url, data=None):
    if "bsky" in url:
        return json.dumps({"feed": [{"post": {"uri": "at://x/1", "record": {"createdAt": bare.isoformat() + zone, "text": f"Arsenal {zone}"}}} for zone in ("Z", "")]})
    return f'<div class="tgme_widget_message_wrap"><div data-post="centredevils/9"><div class="tgme_widget_message_text">t</div><time datetime="{bare.isoformat()}"></time>'
saved_open, saved_telegram, saved_bluesky = alert.open_url, alert.TELEGRAM, alert.BLUESKY
alert.open_url, alert.TELEGRAM, alert.BLUESKY = no_zone, {"centredevils": "centredevils"}, {"a.b": "David Ornstein"}
problems = len(alert.PROBLEMS)
found_posts = alert.collect_posts(datetime.now(timezone.utc) - alert.timedelta(days=1))
assert {p[1] for p in found_posts} == {"t", "Arsenal Z", "Arsenal"} and all(p[0].tzinfo for p in found_posts) and len(alert.PROBLEMS) == problems, found_posts[:3]
alert.open_url, alert.TELEGRAM, alert.BLUESKY = saved_open, saved_telegram, saved_bluesky

# 등급은 매체보다 글쓴이가 먼저고, 여러 명이면 높은 쪽을 쓴다
assert alert.rate("BBC", ["Simon Stone"]) == ("1티어", "Simon Stone (BBC)") and alert.rate("BBC", ["Aadam Patel"]) == ("공신력 매체", "BBC")
assert alert.rate("The Guardian", ["Jamie Jackson", "David Hytner at Wembley"])[0] == "1티어" and alert.rate("The Guardian", ["John Crossman"])[0] == "등급 없음"
assert alert.rate("Fabrizio Romano", []) == ("1.5티어", "Fabrizio Romano") and alert.rate("Manchester United", [])[0] == "구단 공식"
assert alert.rate("centredevils", ["simon stone"]) == ("1티어", "Simon Stone (centredevils)") and alert.rate("ESPN", ["PA"])[0] == "공신력 매체"
# 메일 주소에 든 이름은 목록, 기사 화면 어디에서 읽었든 글쓴이가 아니다
for mail in ("simon.stone@example.com (Bobby Vincent)", "Bobby Vincent <simon.stone@example.com>", "mailto:simon-stone@example.com"):
    assert alert.best([mail]) is None and alert.rate("BBC", [mail]) == ("공신력 매체", "BBC"), mail
# 메일 주소에 바로 붙어 있어도 실제 이름은 지우지 않는다
for named in ("news@example.com (Simon Stone)", "news@example.com(Simon Stone)", "Simon Stone<news@example.com>", "Simon Stone,news@example.co.uk", "news@example.com,Simon Stone",
              "news@example.com/Simon Stone", "Simon Stone|a.b@x.com|Bobby Vincent", "<a href='mailto:news@example.com'>Simon Stone</a>", "Simon Stone @sistoney67"):
    assert alert.best([named]) == ("1티어", "Simon Stone"), named
for url in ("https://example.com/authors/123", "HTTPS://example.com/simon-stone", "//example.com/simon-stone", "www.example.com/simon-stone", "/authors/simon-stone", "https://user:pw@example.com/simon-stone",
            "https://example.com/authors/123?tags=football,news", "https://example.com/a_(football)", "https://example.com/a(b", "https://example.com/a|news", "https://example.com/?a[]=news&b=[x],y"):
    assert alert.plain(url) == "", url
for named in ("Simon Stone https://example.com/a", "https://example.com/a(Simon Stone)", "Simon Stone<https://example.com/a>", "Simon Stone / BBC", "https://example.com/a,Simon Stone", "https://example.com/a?t=b,news Simon Stone", "https://example.com/a|Simon Stone", "Simon Stone (https://example.com/a,b)"):
    assert "simon stone" in alert.plain(named), named
assert alert.plain("mailto:simon-stone@example.com") == alert.plain("simon.stone@mail.example.co.uk") == ""
assert alert.rate("Sebastian Weßling", [])[0] == "1티어" and set(alert.TIERS) < set(alert.COLORS)
assert {n for n in alert.HANDLES.values() if alert.plain(n) not in alert.REPORTERS} == set()
shown = alert.embed("near", datetime.now(timezone.utc), "t", "BBC", "https://x", None, True, ["Simon Stone"])["embeds"][0]
assert shown["color"] == alert.COLORS["1티어"] and shown["footer"]["text"] == "1티어 · Simon Stone (BBC)"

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

# 등급표에 있는 기자의 기사만 받는 매체는 다른 사람 기사를 버린다
by = lambda who: f"<item><title>{who}</title><link>u</link><author>x@y.com ({who})</author><pubDate>{now}</pubDate></item>"
feed = ET.fromstring(f"<r>{by('Alasdair Gold')}{by('Bobby Vincent')}</r>").findall("item")
real_feeds, alert.FEEDS = alert.FEEDS, {"football.london": "f"}
real_searches, alert.SEARCHES = alert.SEARCHES, []
assert [i[1] for i in alert.collect(alert.datetime.now(alert.timezone.utc) - alert.timedelta(days=1))] == ["Alasdair Gold"]
feed = ET.fromstring(f"<r><item><title>t</title><link>u</link><author>simon.stone@example.com (Bobby Vincent)</author><pubDate>{now}</pubDate></item></r>").findall("item")
assert alert.collect(alert.datetime.now(alert.timezone.utc) - alert.timedelta(days=1)) == []  # 메일 주소에 든 이름은 글쓴이가 아니다
for blank in ("", "<author/>", "<author> </author>", "<author>x@y.com</author>", "<author>https://example.com/authors/123</author>", "<author>https://example.com/authors/123?tags=football,news</author>"):  # 글쓴이를 모르는 기사는 버리지 않고 화면에서 확인하게 남긴다
    feed = ET.fromstring(f"<r><item><title>no byline</title><link>u</link>{blank}<pubDate>{now}</pubDate></item></r>").findall("item")
    assert [i[1::3] for i in alert.collect(alert.datetime.now(alert.timezone.utc) - alert.timedelta(days=1))] == [("no byline", [])], blank
# 주소가 없는 항목은 건너뛰고 나머지는 그대로 받는다
feed = ET.fromstring("<r>" + "".join(f"<item><title>{n}</title>{link}<pubDate>{now}</pubDate></item>" for n, link in enumerate(("", "<link/>", "<link> </link>", "<link> u </link>"))) + "</r>").findall("item")
assert [(i[1], i[3]) for i in alert.collect(alert.datetime.now(alert.timezone.utc) - alert.timedelta(days=1))] == [("3", "u")]
feed = ET.fromstring(f"<r><item><title>z</title><link>u</link><pubDate>{alert.datetime.now(alert.timezone.utc):%a, %d %b %Y %H:%M:%S} -0000</pubDate></item></r>").findall("item")
assert [(i[1], bool(i[0].tzinfo)) for i in alert.collect(alert.datetime.now(alert.timezone.utc) - alert.timedelta(days=1))] == [("z", True)]
alert.FEEDS, alert.SEARCHES = real_feeds, real_searches

# 텔레그램 이전 쪽을 못 읽어도 최신 글은 남는다
def fake_page(url):
    if "before=" in url:
        raise OSError("down")
    return ('<div class="tgme_widget_message_wrap"><div data-post="centredevils/9"><div class="tgme_widget_message_text">Sesko out @centredevils</div>'
            '<a href="https://t.me/centredevils/9"><time datetime="2026-12-26T14:00:00+00:00"></a>')
real_open, alert.open_url = alert.open_url, fake_page
assert [p[1:] for p in alert.telegram_posts("centredevils", alert.datetime(2026, 12, 26, tzinfo=alert.timezone.utc))] == [("Sesko out", "centredevils", "https://t.me/centredevils/9")]
# 같은 X 글을 인용한 텔레그램 글도 서로 다른 글로 구분한다. 본문에 걸린 다른 글 주소는 이 글의 주소가 아니다
alert.open_url = lambda url: "".join(f'<div class="tgme_widget_message_wrap"><div data-post="centredevils/{n}"><div class="tgme_widget_message_text">t{n}<a href="https://t.me/centredevils/1">a</a> <a href="https://x.com/a/status/5">x</a></div>'
                                     f'<time datetime="2026-12-27T0{n}:00:00+00:00"></time></div></div>' for n in (7, 8)) if "before" not in url else ""
assert [p[3] for p in alert.telegram_posts("centredevils", alert.datetime(2026, 12, 26, tzinfo=alert.timezone.utc))] == [f"https://x.com/a/status/5#https://t.me/centredevils/{n}" for n in (7, 8)]
# 기사 화면에 적힌 글쓴이를 모두 읽는다
ld = lambda data: f'<script type="application/ld+json">{json.dumps(data)}</script>'
main = {"@type": "NewsArticle", "author": [{"name": "A B", "sameAs": ["u"]}, {"name": "Simon Stone"}]}
alert.open_url = lambda url: ld(main) if "two" in url else '<meta name="author" content="Rob Dawson">'
by = lambda *blocks, extra="": alert.page_authors("".join(map(ld, blocks)) + extra, "https://site/main?rss")
assert by({"@graph": [{"@type": "WebPage"}, main]}) == ["A B", "Simon Stone"]
# 관련 기사, 댓글, 화면 데이터에 있는 다른 기자는 이 기사의 글쓴이가 아니다. 관련 기사가 먼저 나와도 주소로 가려낸다
news = lambda name, **more: {"@type": "NewsArticle", **({"author": {"name": name}} if name else {}), **more}
other, noise = news("Simon Stone", url="https://site/other"), '{"related":[{"author":{"name":"Simon Stone"}}]}'
assert by(other, news("Aadam Patel", mainEntityOfPage={"@id": "https://site/main"}, comment=[{"author": {"name": "Simon Stone"}}]), extra=noise) == ["Aadam Patel"]
assert by(other, news("Aadam Patel", mainEntityOfPage="https://site/main/")) == by([other, news("Aadam Patel", url="https://site/main")]) == ["Aadam Patel"]
assert by(other, news("Aadam Patel", url="https://site/moved"), extra='<link href="https://site/moved" rel="canonical">') == ["Aadam Patel"]
# 관련 기사의 @id 가 "이 화면 주소#..."여도 이 기사로 보지 않고, 후보끼리 글쓴이가 다르면 아무도 고르지 않는다
mine = news("Aadam Patel", url="https://site/main")
assert by(news("Simon Stone", **{"@id": "https://site/main#related"}), mine) == ["Aadam Patel"] == by(news("Simon Stone", url="https://site/other", **{"@id": "https://site/main#related"}), mine)
assert by(news("Simon Stone", url="https://site/other", mainEntityOfPage="https://site/main"), mine) == ["Aadam Patel"] == by(mine, mine)
# 다른 기사라는 주소나 # 이 붙은 식별자는 어느 칸에 어떤 순서로 있어도 이 기사로 보지 않는다
tagged = "https://site/main#related"
for wrong in ({"url": "https://site/other", "mainEntityOfPage": {"@id": tagged}}, {"mainEntityOfPage": {"@id": tagged, "url": "https://site/other"}},
              {"mainEntityOfPage": {"@id": "https://site/main", "url": "https://site/other"}}, {"mainEntityOfPage": {"@id": tagged}},
              {"mainEntityOfPage": tagged}, {"url": tagged}, {"@id": tagged}, {"url": "https://site/other", "@id": "https://site/main"}):
    assert by(news("Simon Stone", **wrong), mine) == by(mine, news("Simon Stone", **wrong)) == ["Aadam Patel"] and by(news("Simon Stone", **wrong)) == [], wrong
# 앞 칸에 # 이 붙은 값이 있어도 뒤 칸의 실제 주소로 이 기사를 알아본다
for right in ({"url": "https://site/main#article", "mainEntityOfPage": {"url": "https://site/main"}}, {"url": "#top", "mainEntityOfPage": "https://site/main"},
              {"mainEntityOfPage": {"url": "https://site/main#x", "@id": "https://site/main"}}, {"mainEntityOfPage": tagged, "@id": "https://site/main"}):
    assert by(other, news("Aadam Patel", **right)) == ["Aadam Patel"], right
assert by(news("Simon Stone", **{"@id": "https://site/main#related"})) == by(news("Simon Stone", url="https://site/main"), mine) == []
# 경로가 같아도 다른 사이트의 기사는 이 기사가 아니다. 사이트를 뺀 주소는 이 사이트로 본다
away = news("Simon Stone", url="https://else.com/main")
assert by(away) == [] and by(away, news("Aadam Patel", url="/main")) == by(away, news("Aadam Patel", url="https://www.site/main")) == ["Aadam Patel"]
# 기사 번호가 주소의 ? 뒤에 있으면 그 번호까지 맞아야 한다
numbered = lambda *blocks: alert.page_authors("".join(map(ld, blocks)), "https://site/story?id=1&utm_source=x")
assert numbered(news("Simon Stone", url="https://site/story?id=2")) == [] and numbered(news("Simon Stone", url="/story?id=2"), news("Aadam Patel", url="/story?id=1")) == ["Aadam Patel"]
# 잘못된 주소가 섞여 있어도 나머지로 판단한다
assert alert.address("https://[bad/1") is None and by(news("Simon Stone", url="https://[bad"), news("Aadam Patel", url="/main")) == ["Aadam Patel"]
# 글쓴이가 이름 없이 주소로만 적혀 있으면 화면 머리말의 글쓴이를 쓴다
nameless = {"@type": "NewsArticle", "url": "/main", "author": {"@id": "https://site/person/1"}}
assert by(nameless, extra='<meta name="author" content="Simon Stone">') == ["Simon Stone"] and by(nameless) == []
assert by(news("https://site/person/1", url="/main"), extra='<meta name="author" content="Simon Stone">') == ["Simon Stone"]
# 어느 것이 이 기사인지 모르거나 글쓴이가 없으면, 화면 머리말의 글쓴이만 믿는다
assert by(other) == by(news("Simon Stone"), news("Aadam Patel")) == by(other, news(None, url="https://site/main")) == by(extra=noise + "<script type='application/ld+json'>x</script>") == []
assert by(other, extra="<meta content='Aadam Patel' name='author'><meta name='author' content='Simon Stone'>") == ["Aadam Patel", "Simon Stone"]
assert alert.read_article("BBC", "https://two")[2] == ["A B", "Simon Stone"] and alert.read_article("ESPN", "https://one")[2] == ["Rob Dawson"]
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
alert.collect = lambda cutoff, daily: [(datetime.now(timezone.utc), one[0]["title"], "BBC", "https://x", [])]
alert.collect_posts = lambda days: []
alert.read_article = lambda source, link: (link, "b", [])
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
alert.STATE.unlink(missing_ok=True)
got.clear()
alert.INTERVIEWS = {"맨시티": "9"}
alert.summarize = lambda *a: {"send": True, "repeat": [], "interview": True, "title": "t", "summary": ["s"]}
alert.main(False)
assert got == [("맨시티", "9"), "토트넘"], got

# 기사와 기자 글은 날짜순으로 섞어 보낸다
alert.STATE.unlink(missing_ok=True)
got.clear()
hour = alert.timedelta(hours=1)
alert.collect = lambda cutoff, daily: [(now - 3 * hour, "Arsenal sign Kane", "BBC", "https://x", []), (now - hour, "Chelsea sign Mbappe", "BBC", "https://x", [])]
alert.collect_posts = lambda cutoff: [(now - 2 * hour, "Sesko out", "centredevils", "https://x", ["simon stone"])]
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
alert.collect = lambda cutoff, daily: [(now, one[0]["title"], "BBC", "https://x", [])]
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
# 이적 소식인지 제목으로 알 수 없는 외국 기사는, 요약이 실패하면 보내지 않고 다음에 다시 시도한다
alert.collect = lambda cutoff, daily: [(now, "Arsenal fan", "Ouest-France", "https://x", [])]
assert sent_before(None) == ([], [], [[], []])
alert.summarize = lambda *a: {"send": True, "repeat": [], "interview": False, "title": "t", "summary": ["s"]}

# 등급표 기자의 소식은 이미 보낸 소식과 내용이 같아도 보내고, 비교도 하지 않는다. 요약이 실패해도 원문 제목으로 보낸다
real_reader = alert.read_article
alert.read_article = lambda source, link: (link, "b", ["Simon Stone"])
alert.collect = lambda cutoff, daily: [(now, one[0]["title"], "BBC", "https://x/new", [])]
assert sent_before([1], 맨시티=city, 토트넘=spurs) == (["맨시티", "토트넘"], [], [[]]) == sent_before(None, 맨시티=city, 토트넘=spurs)
# 같은 기사가 제목이나 주소의 앞부분만 다르게 또 나오면 보내지 않는다
alert.summarize = lambda *a: {"send": True, "repeat": [], "interview": False, "title": "t", "summary": ["s"]}
alert.STATE.unlink()
got.clear()
alert.collect = lambda cutoff, daily: [(now, "Arsenal sign Kane", "BBC", "https://www.bbc.co.uk/a1?rss", []), (now, "Arsenal sign striker Kane", "BBC", "https://www.bbc.com/a1", []), (now, "Arsenal sign forward Kane", "BBC", "https://www.bbc.com/a2", [])]
alert.main(False)
assert got == ["아스널", "아스널"], got
# 제목이 똑같아도 등급표 기자의 서로 다른 기사는 모두 보내고, 등급이 없는 기사는 하나만 보낸다. 다음 실행에서는 다시 읽지도 보내지도 않는다
twins = [(now, "Arsenal sign Kane", source, link, []) for source, link in (("BBC", "https://www.bbc.com/b1"), ("The Athletic", "https://g.com/b2"), ("BBC", "https://www.bbc.com/b3"), ("BBC Sport", "https://e.com/b4"))]
opened = []
for writers, posted in ((["Simon Stone"], 4), ([], 1)):
    alert.STATE.unlink()
    got.clear(), opened.clear()
    alert.read_article = lambda source, link: opened.append(link) or (link, "b", writers)
    alert.collect = lambda cutoff, daily: twins
    alert.main(False), alert.main(False)
    assert got == ["아스널"] * posted and len(opened) == 4, (writers, got, opened)
# 기사 화면을 잠깐 못 읽었으면 겹쳐 보여도 버리지 않고 다시 읽는다. 계속 못 읽으면 그때 버린다. 비슷한 소식이 없으면 바로 보낸다
for second, broken_runs, posted in (("Arsenal sign Kane", 2, 2), ("Arsenal sign striker Kane", 2, 2), ("Arsenal sign Kane", 99, 1), ("Arsenal sign Saka", 99, 2)):
    alert.STATE.unlink()
    got.clear(), opened.clear()
    alert.read_article = lambda source, link: (link, "b", []) if link.endswith("d1") else opened.append(link) or ((link, "", []) if len(opened) <= broken_runs else (link, "b", ["Simon Stone"]))
    alert.collect = lambda cutoff, daily: [(now, "Arsenal sign Kane", "BBC Sport", "https://e.com/d1", []), (now, second, "BBC", "https://www.bbc.com/d2", [])]
    for _ in range(9):
        alert.main(False)
    assert len(got) == posted and len(opened) == (1 if "Saka" in second else 3 if broken_runs == 2 else 7), (second, broken_runs, got, len(opened))
# 같은 기사가 한 실행에 세 번 수집돼도 재시도 횟수는 한 번만 줄어, 여섯 번째 실행까지 못 읽었어도 일곱 번째에 읽히면 보낸다
alert.STATE.unlink()
got.clear()
tries = []
alert.read_article = lambda source, link: (link, "b", []) if link.endswith("d1") else (link, "b", ["Simon Stone"]) if len(tries) == 7 else (link, "", [])
alert.collect = lambda cutoff, daily: tries.append(1) or [(now, "Arsenal sign Kane", "BBC Sport", "https://e.com/d1", [])] + [(now, "Arsenal sign Kane", "BBC", "https://www.bbc.com/d2", [])] * 3
for sent in (1, 1, 1, 1, 1, 1, 2, 2):
    alert.main(False)
    assert len(got) == sent, (len(tries), got)
alert.collect = lambda cutoff, daily: twins
# 주소가 잘못된 기사나 기록이 있어도 멈추지 않고 나머지를 보낸다
alert.STATE.write_text(json.dumps([{"kind": "near", "title": "x", "team": "아스널", "link": "https://[bad", "at": now.isoformat()}]), encoding="utf-8")
got.clear()
alert.read_article = lambda source, link: (link, "b", ["Simon Stone"])
alert.collect = lambda cutoff, daily: [(now, "Arsenal sign Kane", "BBC", link, []) for link in ("https://[bad/2", "https://www.bbc.com/e1")]
alert.main(False)
assert got == ["아스널"] * 2, got
alert.collect = lambda cutoff, daily: twins
# 핵심 기준: 다른 기자가 같은 내용을 전하면 보내고, 같은 기자가 같은 내용을 다시 전하면(다른 계정이 옮긴 것도) 보내지 않는다
said = [("Fabrizio Romano", "Mainoo to Napoli, here we go"), ("David Ornstein", "Mainoo joins Napoli"), ("Fabrizio Romano", "Mainoo deal with Napoli is done, confirmed"),
        ("centredevils", "Mainoo to Napoli [@FabrizioRomano]"), ("centredevils", "Mainoo to Napoli [@sistoney67]"), ("Fabrizio Romano", "Man Utd want Baleba")]
alert.STATE.unlink()
alert.collect = lambda cutoff, daily: []
alert.collect_posts = lambda cutoff: [(now + alert.timedelta(seconds=n), text + " Man Utd", who, f"https://t.me/a/{n}", alert.credited(text) if who in alert.RELAYS else []) for n, (who, text) in enumerate(said)]
compared, out = [], []
def same_story(when, title, source, body, past=()):
    compared.append(len(past))
    return {"send": True, "repeat": [n for n, t in enumerate(past, 1) if "Mainoo" in t and "Mainoo" in title], "interview": False, "chat": False, "title": title, "summary": ["s"]}
kept_summary, alert.summarize = alert.summarize, same_story
alert.post = lambda url, payload, thread=None: out.append(payload["embeds"][0]["footer"]["text"].split(" · ")[1]) or "id"
alert.main(False), alert.main(False)
assert out == ["Fabrizio Romano", "David Ornstein", "Simon Stone (centredevils)", "Fabrizio Romano"] and compared == [0, 0, 1, 1, 0, 1], (out, compared)
alert.post, alert.summarize, alert.collect, alert.collect_posts = fake_post, kept_summary, lambda cutoff, daily: twins, lambda cutoff: []
# 이미 보낸 등급 없는 기사와 제목이 같은 등급표 기자의 기사도 보낸다
alert.STATE.unlink()
got.clear()
alert.read_article = lambda source, link: (link, "b", ["Simon Stone"] if link.endswith("b3") else [])
alert.main(False)
assert got == ["아스널"] * 2, got
# 경로가 같아도 사이트나 기사 번호가 다르면 다른 기사다. 유입 표시만 다르면 같은 기사다
same = lambda a, b: alert.address(a) == alert.address(b)
assert same("https://www.bbc.co.uk/sport/a1?at_medium=RSS&at_campaign=rss", "https://www.bbc.com/sport/a1/") and same("https://africa.espn.com/id/5", "https://www.espn.co.uk/id/5?utm_source=x")
assert not same("https://www.bbc.com/news/1", "https://www.espn.com/news/1") and not same("https://site.com/story?id=1", "https://site.com/story?id=2")
for other in ("https://example.org/news/1", "https://example.co.uk/news/1", "https://blog.example.com/news/1", "https://bbc.example.com/news/1"):
    assert not same("https://example.com/news/1", other), other
assert same("https://www.example.com/news/1", "https://example.com/news/1") and not same("https://www.bbc.com/news/1", "https://bbc.example.com/news/1")
assert alert.address("https://x") is alert.address("") is alert.address(None) is None
alert.STATE.unlink()
got.clear()
alert.read_article = lambda source, link: (link, "b", ["Simon Stone"])
alert.collect = lambda cutoff, daily: [(now, "Arsenal sign Kane", source, link, []) for source, link in (
    ("BBC", "https://www.bbc.com/news/1"), ("BBC Sport", "https://www.espn.com/news/1"), ("BBC Sport", "https://www.espn.com/news/1?id=2"), ("BBC", "https://www.bbc.co.uk/news/1?at_medium=RSS"))]
alert.main(False)
assert got == ["아스널"] * 3, got
# 기자 글: 다른 기자의 똑같은 글은 보내고, 같은 기자가 똑같이 다시 올린 글은 한 번만 보낸다
alert.collect = lambda cutoff, daily: []
alert.STATE.unlink()
got.clear()
alert.collect_posts = lambda cutoff: [(now, "Here we go! Kane to Arsenal", who, f"https://x.com/p/{n}", []) for n, who in enumerate(("Fabrizio Romano", "David Ornstein", "Fabrizio Romano"))]
alert.main(False), alert.main(False)
assert got == ["아스널"] * 2, got
# id 가 없는 옛 기록은 제목으로 알아보고 다시 보내지 않는다
alert.STATE.write_text(json.dumps([{"kind": "post", "title": "Here we go! Kane to Arsenal", "team": "아스널", "at": now.isoformat()}]), encoding="utf-8")
got.clear()
alert.main(False)
assert got == [], got
alert.read_article, alert.collect_posts = real_reader, lambda cutoff: []

# 미리보기도 같은 기준으로 거르고, 글쓴이를 아직 모르는 기사는 그렇다고 적는다
import contextlib, io
alert.collect = lambda cutoff, daily: [(now, "Arsenal sign Kane" + " today" * ("c5" in link), source, link, writers) for source, link, writers in (
    ("BBC", "https://www.bbc.com/c1", ["Simon Stone"]), ("BBC Sport", "https://e.com/c2", ["Rob Dawson"]), ("BBC", "https://www.bbc.co.uk/c1", ["Simon Stone"]), ("BBC Sport", "https://e.com/c3", []), ("football.london", "https://f.com/c4", []), ("ESPN", "https://e.com/c5", ["PA Media"]))]
alert.collect_posts = lambda cutoff: [(now, "Here we go! Kane to Arsenal", who, f"https://x.com/p/{n}", []) for n, who in enumerate(("Fabrizio Romano", "David Ornstein", "Fabrizio Romano"))]
with contextlib.redirect_stdout(io.StringIO()) as shown:
    alert.main(True)
shown = shown.getvalue().splitlines()
assert len(shown) == 7 and [("확인 전]" in s, "일 때만" in s) for s in shown if "sign Kane" in s] == [(False, False), (False, False), (True, False), (False, True), (False, False)], shown
alert.collect, alert.collect_posts = lambda cutoff, daily: [], lambda cutoff: []

# 전달 계정: 인터뷰는 출처와 상관없이 인터뷰 스레드로, 그 밖의 글은 등급표 기자가 출처일 때만 보낸다
alert.INTERVIEWS = {"맨유": "9"}
for authors, interview, posted in (([], True, [("맨유", "9")]), ([], False, []), (["simon stone"], False, ["맨유"]), (["simon stone"], True, [("맨유", "9")])):
    alert.STATE.unlink(missing_ok=True)
    got.clear()
    alert.collect_posts = lambda cutoff: [(now, "Poch on Sesko [sky]", "centredevils", "https://t.me/centredevils/1", authors)]
    alert.summarize = lambda *a: {"send": True, "repeat": [], "interview": interview, "title": "t", "summary": ["s"]}
    alert.main(False), alert.main(False)
    assert got == posted, (authors, interview, got)
# 잡담은 잡담 스레드로 알람 없이 사진과 함께 보내고, 정리본에는 넣지 않는다. 같은 문구의 다른 글도 보내고, 전달 계정이 아니면 보내지 않는다
real_chats, real_photo, alert.CHATS, alert.photo = alert.CHATS, alert.photo, {"맨유": "7"}, lambda link: "https://p/1.jpg"
quiet = []
alert.post = lambda url, payload, thread=None: quiet.append((url, thread, payload)) or "id"
alert.summarize = lambda *a: {"send": False, "repeat": [], "interview": True, "chat": True, "title": "t", "summary": ["s"]}
alert.STATE.unlink()
alert.collect_posts = lambda cutoff: [(now, "Bruno on Instagram.", who, f"https://t.me/{who}/{n}", []) for n, who in ((1, "centredevils"), (2, "centredevils"), (3, "Fabrizio Romano"))]
credit = lambda names: [(*p[:4], names if p[2] == "centredevils" else []) for p in alert_posts(None)]
alert_posts = alert.collect_posts
for send, names, posted in ((False, ["simon stone"], ["7", "7"]), (True, ["simon stone"], [None]), (False, [], ["7", "7"])):  # 등급표 기자가 출처로 적힌 잡담도 같다. 소식이면 하나만
    quiet.clear()
    alert.STATE.unlink(missing_ok=True)
    alert.collect_posts = lambda cutoff: [p for p in credit(names) if p[2] == "centredevils"]
    alert.summarize = lambda *a: {"send": send, "repeat": [], "interview": False, "chat": True, "title": "t", "summary": ["s"]}
    alert.main(False), alert.main(False)
    assert [q[1] for q in quiet] == posted, (send, names, quiet)
quiet.clear()
alert.STATE.unlink()
alert.collect_posts = alert_posts
alert.summarize = lambda *a: {"send": False, "repeat": [], "interview": True, "chat": True, "title": "t", "summary": ["s"]}
alert.main(False), alert.main(False)
assert [q[:2] for q in quiet] == [("맨유", "7")] * 2 and all(q[2]["flags"] == 4096 and q[2]["embeds"][0]["image"] == {"url": "https://p/1.jpg"} and "잡담" in q[2]["embeds"][0]["title"] for q in quiet), quiet
assert [h["kind"] for h in json.loads(alert.STATE.read_text(encoding="utf-8")) if h.get("link")] == ["chat"] * 2 and "chat" not in alert.KINDS
for interview, title, posted in ((True, "t", 2), (False, "t", 0), (True, "", 0)):
    quiet.clear()
    alert.STATE.unlink()
    alert.summarize = lambda *a: {"send": False, "repeat": [], "interview": interview, "chat": False, "title": title, "summary": ["s"]}
    alert.main(False)
    assert [q[1] for q in quiet] == ["7"] * posted, (interview, title, quiet)
# id 가 없는 옛 기록: 전달 계정은 문구가 같아도 새 글이면 보내고, 이미 보낸 그 글은 다시 보내지 않는다
quiet.clear()
alert.STATE.write_text(json.dumps([{"kind": "skip", "title": "Bruno on Instagram.", "at": now.isoformat()},
                                   {"kind": "post", "title": "Bruno on Instagram.", "team": "맨유", "link": "https://t.me/centredevils/1", "at": now.isoformat()}]), encoding="utf-8")
alert.summarize = lambda *a: {"send": False, "repeat": [], "interview": False, "chat": True, "title": "t", "summary": ["s"]}
alert.main(False), alert.main(False)
assert [q[2]["embeds"][0]["url"] for q in quiet] == ["https://t.me/centredevils/2"], quiet
# 옛 기록에 X 주소로 남은 글: 문구와 X 주소가 모두 같으면 이미 보낸 글이고, 하나라도 다르면 새 글이다
quiet.clear()
alert.STATE.write_text(json.dumps([{"kind": "post", "title": "Bruno 1", "team": "맨유", "link": "https://x.com/a/status/5", "at": now.isoformat()}]), encoding="utf-8")
kept_posts = alert.collect_posts
alert.collect_posts = lambda cutoff: [(now, title, "centredevils", f"https://x.com/a/status/{x}#https://t.me/centredevils/{n}", []) for n, title, x in ((1, "Bruno 1", 5), (2, "Bruno 2", 5), (3, "Bruno 1", 6))]
alert.main(False), alert.main(False)
assert len(quiet) == 2, quiet
# 닷새 전에 보낸 글도 번호가 같으면 다시 보내지 않는다. 제목만 같은 닷새 전 글은 막지 않는다
quiet.clear()
old_day = (now - 120 * hour).isoformat()
alert.collect_posts = lambda cutoff: [(now, "Bruno 1", "centredevils", f"https://t.me/centredevils/{n}", []) for n in (1, 2, 3)]
alert.STATE.write_text(json.dumps([{"kind": "chat", "title": "Bruno 1", "team": "맨유", "id": alert.identity("https://t.me/centredevils/1"), "source": "centredevils", "at": old_day},
                                   {"kind": "post", "title": "Bruno 1", "team": "맨유", "link": "https://t.me/centredevils/2", "at": old_day}]), encoding="utf-8")
alert.main(False)
assert [q[2]["embeds"][0]["url"] for q in quiet] == ["https://t.me/centredevils/3"], quiet
# 닷새 전 기록이 인용한 X 주소로 남아 있어도 마찬가지다
quiet.clear()
alert.STATE.write_text(json.dumps([{"kind": "post", "title": "Bruno 1", "team": "맨유", "link": "https://x.com/a/status/5", "at": old_day}]), encoding="utf-8")
alert.collect_posts = lambda cutoff: [(now, title, "centredevils", f"https://x.com/a/status/5#https://t.me/centredevils/{n}", []) for n, title in ((1, "Bruno 1"), (2, "Bruno 2"))]
alert.main(False)
assert len(quiet) == 1 and [h["title"] for h in json.loads(alert.STATE.read_text(encoding="utf-8")) if h["kind"] == "chat"] == ["Bruno 2"], quiet
alert.collect_posts = kept_posts
# 같은 X 글을 인용한 다른 글도 모두 보내고, 근거는 X 글, 사진은 각 텔레그램 글에서 가져온다
quiet.clear()
alert.STATE.unlink()
plain_posts, alert.photo = alert.collect_posts, lambda link: link
alert.collect_posts = lambda cutoff: [(now, f"Bruno {n}", "centredevils", f"https://x.com/a/status/5#https://t.me/centredevils/{n}", []) for n in (7, 8)]
alert.summarize = lambda *a: {"send": False, "repeat": [], "interview": False, "chat": True, "title": "t", "summary": ["s"]}
alert.main(False), alert.main(False)
assert [(q[2]["embeds"][0]["url"], q[2]["embeds"][0]["image"]["url"]) for q in quiet] == [("https://x.com/a/status/5", f"https://t.me/centredevils/{n}") for n in (7, 8)], quiet
# 보낸 뒤에 인용한 X 주소가 빠지거나 바뀌어도 같은 글이다
for cited in ("", "https://x.com/a/status/6#"):
    alert.collect_posts = lambda cutoff: [(now, f"Bruno {n}!", "centredevils", f"{cited}https://t.me/centredevils/{n}", []) for n in (7, 8)]
    alert.main(False)
    assert len(quiet) == 2, (cited, quiet[2:])
alert.collect_posts, alert.photo = plain_posts, lambda link: "https://p/1.jpg"
# 소식과 인터뷰는 그대로 알람이 울린다. 똑같이 다시 올린 인터뷰는 한 번만 보낸다
quiet.clear()
alert.STATE.unlink()
alert.summarize = lambda *a: {"send": True, "repeat": [], "interview": True, "chat": True, "title": "t", "summary": ["s"]}
alert.main(False)
assert [q[:2] for q in quiet] == [("맨유", "9")] and "flags" not in quiet[0][2], quiet
alert.post, alert.CHATS, alert.photo = fake_post, real_chats, real_photo
real_open, alert.open_url = alert.open_url, lambda url: """<i class="tgme_widget_message_user_photo"><img src="https://p/me.jpg"></i><a class="tgme_widget_message_photo_wrap x" style="width:1px;background-image:url('https://p/2.jpg?a=1&amp;b=2')">"""
assert alert.photo("https://t.me/centredevils/1") == "https://p/2.jpg?a=1&b=2" and alert.photo("https://x.com/a/status/1") is None
alert.open_url = real_open

alert.INTERVIEWS, alert.collect_posts = {}, lambda cutoff: []
alert.summarize = lambda *a: {"send": True, "repeat": [], "interview": False, "title": "t", "summary": ["s"]}

# 목록에 글쓴이가 없으면 기사 화면에서 확인한다: 등급 기자면 보내고, 아니면 버리고, 화면을 못 읽으면 다시 확인
alert.collect = lambda cutoff, daily: [(now, "Arsenal sign Kane", "football.london", "https://x", [])]
real_read, reads = alert.read_article, []
for found, posted, looked in (("b", ["John Cross"]), ["아스널"], 1), (("b", ["Bobby Vincent"]), [], 1), (("", []), [], 2):
    alert.STATE.unlink(missing_ok=True)
    got.clear(), reads.clear(), alert.PROBLEMS.clear()
    alert.read_article = lambda source, link: reads.append(1) or (link, *found)
    alert.main(False), alert.main(False)
    assert got == posted and len(reads) == looked, (found, got, reads)
    assert len(alert.PROBLEMS) == (2 if looked == 2 else 0), alert.PROBLEMS  # 못 읽은 것은 문제로 남겨, 지난 소식을 올릴 때 빠진 것을 알린다
# 등급이 없는 채로 올라올 수 있는 곳은 없다. ESPN 과 가디언도 등급표 기자나 PA 의 기사만 보낸다
assert {s for s in [*alert.TRUSTED, *alert.FOREIGN, *alert.BLUESKY.values(), *alert.TELEGRAM.values()] if alert.rate(s, [])[0] == "등급 없음"} - alert.LISTED_ONLY - alert.RELAYS == {"Premier League"}
for source, writer, posted in (("ESPN", "Rob Dawson", 1), ("ESPN", "ESPN", 0), ("The Guardian", "Jamie Jackson", 1), *(("The Guardian", pa, 1) for pa in ("PA", "PA Media", "Press Association")), ("ESPN", "BBC", 0), ("ESPN", "BBC Sport", 0), ("The Guardian", "The Athletic", 0), ("The Guardian", "John Crossman", 0), ("talkSPORT", "Simon Stone", 0)):
    alert.STATE.unlink(missing_ok=True)
    got.clear()
    alert.read_article = lambda source, link: (link, "b", [writer])
    alert.collect = lambda cutoff, daily: [(now, "Arsenal sign Kane", source, "https://x", [])]
    alert.main(False)
    assert len(got) == posted, (source, writer, got)
alert.collect = lambda cutoff, daily: [(now, "Arsenal sign Kane", "football.london", "https://x", [])]
# 본문만 읽히고 글쓴이가 비어 있으면 등급표 외 기자로 보지 않고 다시 확인한다. 끝내 없으면 버린다
for found_at, posted, looked, text in ((3, ["아스널"], 3, "b"), (99, [], 7, "b"), (3, ["아스널"], 3, ""), (99, [], 7, "")):  # 화면을 아예 못 읽는 기사도 끝없이 다시 보지 않는다
    alert.STATE.unlink(missing_ok=True)
    got.clear(), reads.clear(), alert.PROBLEMS.clear()
    alert.read_article = lambda source, link: reads.append(1) or (link, text, ["John Cross"] if len(reads) == found_at else [""])
    for _ in range(9):
        alert.main(False)
    assert got == posted and len(reads) == looked and len(alert.PROBLEMS) == looked - 1, (found_at, got, len(reads), alert.PROBLEMS)
# 지난 소식을 올리는 중이면 빠진 것을 실패로 알리고, 다시 돌리면 그 기사를 보낸다
alert.STATE.unlink()
got.clear(), reads.clear(), alert.PROBLEMS.clear()
alert.read_article = lambda source, link: reads.append(1) or (link, "b", ["John Cross"] if len(reads) == 2 else [])
alert.os.environ["SINCE"] = "2026-12-20"
try:
    alert.main(False)
    raise SystemExit("빠진 지난 소식을 알리지 않음")
except RuntimeError:
    pass
alert.PROBLEMS.clear()
alert.main(False)
assert got == ["아스널"], got
del alert.os.environ["SINCE"]
# 기사 화면의 머리말이나 구조화된 정보에 메일 주소가 섞여 있어도 등급 기자의 기사로 보지 않는다
mail, real_open = "simon.stone@example.com (Bobby Vincent)", alert.open_url
for page, posted in ((f'<meta name="author" content="{mail}">', []), (ld({"@type": "NewsArticle", "author": {"name": mail}}), []),
                     ('<meta name="author" content="news@example.com (Simon Stone)">', ["아스널"])):
    alert.open_url = lambda url: page + "<p>" + "b" * 50 + "</p>"
    alert.STATE.unlink(missing_ok=True)
    got.clear()
    alert.read_article = page_reader
    alert.main(False)
    assert got == posted, (page, got)
alert.open_url = real_open

# 버린 기사와 제목이 같아도, 다른 매체 기사나 등급 기자가 쓴 다른 기사는 보낸다
alert.STATE.unlink(missing_ok=True)
got.clear()
same_title = lambda source, link: (now, "Arsenal sign Kane", source, link, [])
alert.read_article = lambda source, link: (link, "b", ["John Cross" if link == "https://good" else "Bobby Vincent"])
alert.collect = lambda cutoff, daily: [same_title("football.london", "https://bad")]
alert.main(False)
assert got == []
for source, link in (("BBC", "https://bbc"), ("The Mirror", "https://good")):
    alert.STATE.write_text(json.dumps([h for h in json.loads(alert.STATE.read_text(encoding="utf-8")) if h["kind"] == "skip"]), encoding="utf-8")
    got.clear()
    alert.collect = lambda cutoff, daily: [same_title("football.london", "https://bad"), same_title(source, link)]
    alert.main(False)
    assert got == ["아스널"], (source, got)
alert.read_article = real_read

# 긴 기사 제목도 끝까지 넘겨야 뒷부분의 새 소식을 알아본다
long = one[0]["title"] + " after weeks of talks over the fee, the wages and the length of the contract" + " as Rodrygo joins too"
alert.collect = lambda cutoff, daily: [(now, long, "BBC", "https://x", [])]
alert.STATE.unlink(missing_ok=True)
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
