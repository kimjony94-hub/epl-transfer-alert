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
]
for title, source, want in CASES:
    assert classify(title, source) == want, (title, classify(title, source), want)

sent = [{"kind": "near", "title": "Richarlison set for Trabzonspor transfer after Tottenham agree deal"}]
assert is_repeat("near", "Trabzonspor agree fee for Spurs striker Richarlison", sent)
assert not is_repeat("official", "Richarlison joins Trabzonspor from Spurs", sent)
assert not is_repeat("near", "Real Madrid agree deal for Arsenal defender Saliba", sent)
assert is_repeat("official", "Richarlison joins Trabzonspor from Spurs", [{"kind": "official", "title": "Richarlison departs"}])
# 기자 글은 같은 선수의 후속 소식도 보내고, 똑같은 글만 막는다
assert not is_repeat("post", "Here we go! Nusa to Arsenal", [{"kind": "post", "title": "Arsenal open talks for Antonio Nusa"}])
assert is_repeat("post", "Here we go! Nusa to Arsenal", [{"kind": "skip", "title": "Here we go! Nusa to Arsenal"}])
print("ok")
