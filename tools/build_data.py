"""works_raw.json（第一階段分類）→ 網站用 works.json：修正分類、合併版本與系列、手動片名、職稱、精選標記。"""
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
RAW, OUT = sys.argv[1], sys.argv[2]
W = {w["id"]: w for w in json.load(open(RAW, encoding="utf-8"))}

# ---------- 分類修正 ----------
for w in W.values():
    if w["cat"] == "teaser" and "官方MV" in w["title"] and w["dur"] > 150:
        w["cat"] = "mv"
    if w["channel"].startswith("添翼音樂") and w["cat"] == "cf":
        w["cat"] = "mv"
for k, v in {"E85n7GjC9l8": "cf", "wuYzSxv2v5k": "game", "IRJMiDIhmTk": "mv", "kQ09gGSSAbM": "mv",
             "T3KUnL7khAU": "mv", "_Sv68D78ND0": "mv", "wrV1zSi3fe0": "mv", "XWsQX0B7lVw": "film",
             "ux6nDQh-jIg": "other", "6rBVb_c_NiI": "other",
             "2vIYgAL3mk4": "press", "3oJCwysAXdI": "press", "zL1WyTkhjxc": "press"}.items():
    W[k]["cat"] = v
for k in ["byOH5a3S2dA", "w2YTKTP1Ryk", "WMtHgUIU97E", "CWinf4jeSf4", "J27j1V0-T_0", "5mR8wa-qU_w", "knUh8Q0o3wM",
          "CaystQUE-NU", "slFhS7gh_Og", "LHdBnH5I8iI", "M6Z3AYMnAhM"]:
    W[k]["cat"] = "drop"

# ---------- 合併：主版本 <- 其他版本（連同對方已合併的版本） ----------
MERGE = {
    "s7Vao61aufo": ["wOybof0XW1s"], "Lt5HbuEpZQM": ["TdqlocTTi3w"], "A6wyT4teWM8": ["jS56yioGs8k"],
    "cFlpzbyKe8M": ["ffiqQ3XiAyY"], "EDLq7II5esY": ["VYRxP8h0sCo"], "XbUTw50yRiE": ["AORlzUc6VlQ"],
    "nESYzGH0o4k": ["v0I6-XVv8qQ"], "ELad7LYiuMo": ["pkT9TYQs2RE"], "Y6_A87HOHLo": ["T9P-0vXL-Ck"],
    "LpsrGnZLKMk": ["HA8RjgvXWss"], "14IQFvTreT0": ["IoMXg3PP1As", "OPK0KSIApWQ", "K7YYxysXbe4"],
    "xLVoPZMcfzk": ["MfYoHhXW2Yo", "wlCGSHc7xTY", "6-GWtH2EBHg"], "Xm__sH2T_NE": ["gkePpYM_tCQ", "B6W19XL-Ifw"],
    "dHoV6cxSAsw": ["Li_DEJh9KFM"], "cPGq_J35Now": ["QUqA3rD5c-g", "trL4WMeuvI8"], "PXIfQlRxTe4": ["wiSrmFwzawU"],
    "L-d6PXm5g-w": ["xoGxLUQNsOI"], "7XXdh9YMW4k": ["318zBVFvMFg", "U1Qe_9Cslgg"],
    "bgs3pdwm5eM": ["EQApJzGT2jg"], "H__nHAvncdQ": ["BBDHqXhlg1g"], "oFjJK3hv0-4": ["Sr5V_SoGmNI", "mU2MRc9eitA"],
    "HV_eRkF2e8Q": ["IAWsZ-mtrRQ", "lHFqsJvttsY"],
    "uDfc02OVA8o": ["A7V4O9kFLvE", "WdGIzPuXov0", "5MdYs_brgrI", "GzEGqtbs56o", "wuYzSxv2v5k"],
    "wd2c6QcTJsQ": ["X6HUUMOOk70"], "ZdU8yB0bLWU": ["u_gF2hO88ac"], "Wq9LFc0WkCg": ["L2og0nAOeik", "RAx49MSvbkY"],
    "dc47V7GK-4c": ["z-TF0J_FQ3Q"], "7t2f6IDbpG4": ["ohoonb_Bbn4", "8bADax77aFQ", "2qFZwaYQOuA"],
}
for main, alts in MERGE.items():
    m = W[main]
    m.setdefault("versions", [])
    for a in alts:
        x = W[a]
        m["versions"].append({"id": a, "dur": x["dur"], "title": x["title"]})
        m["versions"].extend(x.pop("versions", []))
        x["cat"] = "alt"
for w in W.values():
    w["views_total"] = w["views"] + sum(W[v["id"]]["views"] for v in w.get("versions", []))

# ---------- 片名 ----------
MV = """R2V9sHAlLuQ|玖壹壹|來個蹦蹦|feat. Ella 陳嘉樺
H6SShCF58-U|方泂鑌|最笨的人是我|
W9Fq1HC_5hg|告五人|帶我去找夜生活|
j7mNwY6IJmQ|草屯囝仔|愛我你會死 2018|feat. 玖壹壹 洋蔥
EjdvI22Bmuo|囝仔|放蕩不羈|草屯囝仔 × 臭屁嬰仔
YB7rz_2R2rs|玖壹壹|LOCAL|
Qly4kNtckkg|李玖哲|Will You Remember Me|
VS1lvYuW3LQ|王心凌|大眠|
6Xu-TGL-_qk|告五人|愛在夏天－盛夏之約|
saiJbqHBuew|魏如萱|你啊你啊|
alGf_zlkz98|玖壹壹|恐怖情人|
kELXLkU08aY|草屯囝仔|想你的形影|
o7aM7oD23wI|玖壹壹|沒你我沒差|
asI8GXXoh7M|玖壹壹|一生只督妳一人|電影《請問，還有哪裡需要加強》主題曲
Betj_SwYX4s|玖壹壹|最後的歹勢|
daR7z0usVkg|方泂鑌|一千個晚安|三立 × Netflix 華劇《一千個晚安》片頭曲
Ay5wB1e1ORc|告五人|同樣一個你|
niTLq6CJAFk|玖壹壹|BROMAN|
-Zp5YtwBfFA|蕭煌奇|內傷|
dH4U-xYei1E|玖壹壹|世界都看見|
LR9-6ffkACI|玖壹壹|大家樂|feat. 阿聖
dAJrw5x3b4w|林俊傑|小瓶子|
kLdQsoFvIgU|玖壹壹|打工度假 Working Holiday|
sPdup528aHo|糯米糰|三八阿花吹喇叭|電影《總舖師》主題曲
JAFysckZUqo|玖壹壹|南北二路|
mYoehg88pcY|玖壹壹|末日派對|feat. 徐若瑄
sXGGJpUX9R8|玖壹壹|AMIGO|
yUWAYvfQ0dA|八三夭|鋼鐵人|
BR09PGobYPk|告五人|帶你飛|
mIbkGxTDUUw|告五人|從未見過的海|Netflix 影集《影后》序曲
jTyZ3EgrnQE|梁文音|初戀|
ca2JTLkNUfg|李玖哲|Stay|
e9W_c9-QEbs|王心凌|MY! CYNDI!|
k3LrCMcmUHE|玖壹壹|戰場傳說|《傳說對決》2022 新年主題曲
aTO52QiXRKQ|瑪菲司|MY LOVE|特別演出：崔振赫
Huscci4r_bk|梁心頤|戒掉你|
BFAuO-mrhcA|玖壹壹 春風|有你有我|feat. 王識賢
BxjZcGTUWJM|魚丁糸|終點起點|
l-QRljVE45w|蕭煌奇|說故事的歌|
VOD8RuFHHxc|Ty.|凹造型|
d1-n99hjnYw|飛踢胖 FATTY|我是你哥哥|
EDLq7II5esY|李玖哲|最壞的最好|電影《你那邊怎樣，我這邊OK》台灣線片尾曲
7up3wnrvNpU|玖壹壹|DB|feat. Jannine Weigel、Linh Ngọc Đàm
AX9bl_S5oZw|丁噹|女字旁|戲劇《台北女子圖鑑》片尾曲
zSai5_ZBDp0|鐘昀呈|分開的結果|
XbUTw50yRiE|李玖哲|人間失格|電影《你那邊怎樣，我這邊OK》新加坡線片尾曲
EgWuyXehy_0|戴愛玲|為你幸福過的我|
eJo2_lwXC1o|梁文音|還能幸福嗎|
kcwdsNcWEqw|玖壹壹|安娜比|
7Qx3nMlaxSU|梁文音|好好對待她|
CYlXud2uFIE|李玖哲|從來沒愛錯|主演：丁強
rLu9ngjqhio|張信哲|在不在|
SiY1BWr8Uv8|玖壹壹|當我沒愛過|
Lqrl43wP1fw|吳霏|But I|
REkK7rVtXbc|陳卓琳 Jordin|純屬友誼|
XXHt9U8Jkv0|徐懷鈺|我們的故事|
H4dBBOBWEOs|蕭秉治|我愛你一句話|feat. 玖壹壹 洋蔥
dWxQ4TuLl78|盧廣仲|天然的最好|
cFlpzbyKe8M|小宇 宋念宇|臉|
nFfo1hx65dA|齊一|這個年紀|
q55S3PA7mTI|這群人 TGOP|十年的我|
aESorCV0E7s|方泂鑌|把你還給你|
RehxIsYECTY|方泂鑌|時光機器|
t0Tw3CRdhmg|吳克群|後勁|
jrYrDD23bBc|張立昂|說說話|
ZA0y4ukkMGk|鄭心慈|對的自己|
cFHAn_20sKc|王心凌|到處不存在的我|
JV_Jblm3XU0|玖壹壹|健康伯|
VgOuMHMItCw|林逸欣|無聊的大人|
jd3LfcI4HvE|小男孩樂團|旅行公路|
pQRwBJCdTP0|郭書瑤|膚淺|feat. CuzyBoii
4PPWCQUs8U4|阿跨面|愛了傷過份|
ydgupiJDSo4|梁靜茹|昨天，一點愛|
8C7oNwe20vQ|嚴正嵐|告白|三立華劇《一千個晚安》插曲
87LHRkAkmAs|王大文|你的宇宙|
nGGBia07vac|吳汶芳|火金姑|
0CBNC8h0EMA|張信哲|無別|
Z7hyNxqVwFw|鄭宜農|千千萬萬|
qYv13p1t6k8|李宓|出嫁|feat. 風田
BmPVLl1wQjo|魏如萱|你還是你嗎|
4qanOwHqltY|江美琪|家珍|
wlRuo8JDUtw|MC HotDog 熱狗|Start From The Bottom|
IDEZrcFwr9E|理想混蛋|頑強|
YPAa1gROMmA|韓菲|煙花雨|
WqkdhD9abSQ|艾怡良|我想我挺好的|TOYOTA 廣告曲
r_DyjiUdAdE|林俊傑|SHOW THE WORLD|
mmUC4OxUd_Y|林逸欣|想都沒想過|
AiILNoAmEiM|Ty.|書沒讀好|
qQtIlBC__1s|王大文|國際太空站|
uf1yhz_egVs|郁采真|如果世界 真的有另一邊|樂團版
vNwHOotkre8|戴愛玲|歹姐妹仔|feat. 黃妃
bW5O5TrdPfc|大淵MUTA|迪士淵|
5DbYON3xA2g|草屯囝仔|純情賀爾蒙|
HdCq0si14R8|鐘昀呈|DANCING GOOD GOOD|
ZSeDR9l-7Nc|李宓|新娘紗|
HepoCMGXBeI|趙傳|看不見的地方|
YXcuZilZjPw|VH (Vast & Hazy)|文明|
aIvhlLlL68A|蔡黃汝|預言|
_lGnRQHv0DU|草屯囝仔|按呢敢閣有意義|
E3gJN-W_W80|郁采真|相逢的人，會再相逢|樂團版
mgXjWU96x5A|VH (Vast & Hazy)|夜行樂園|
E_MAvP_d9S4|Crispy脆樂團|你說風景無法帶走|
X_tvscwwU-Y|鐘昀呈|天灰灰|
zEuVUGyyMOk|徐靖玟|打聽|
lQ6vaGTCPc4|江美琪|我們都是有歌的人|
ZUxlUlykrDE|忒修斯 Theseus|凡勢|
2xE-29Cpbo4|好樂團|最後一根稻草|
IRJMiDIhmTk|蔣卓嘉|看不見的傷最痛|導演解答版｜LINE TV《HIStory4 近距離愛上你》片尾曲
uHveB1RAD_0|好樂團|回到木星|
iL9eeNVcpb0|信|說說臉|
tVvshz4_aJk|胡鬧一番|牽你的手|
2kxeL27I2ns|徐靖玟|聽某某誰說|
jtxhPZb2wg4|新寶島康樂隊|拖拉庫|
zgc7RGBzLc4|蔡旻佑|改口|
6PUBlCbOd-8|新寶島康樂隊|OKINAWA Blues|feat. 趙詠華
s6-hGBYyKfE|徐若瑄|莫等以後|feat. 蕭煌奇
QanKPWrfjBg|張棟樑|不召之臣|
Ac-o4uVE8Es|達康.come|明天我會是更好的人嗎|
YyDaZt-LlVs|饒舌霹靂雙人組|嘻哈不會死|阿跨面 × 寶寶熊
VSqg1ZOoqqU|任賢齊|你也在這裡|
1zJe5aopFr8|江美琪|抵抗力|
pVTMj4wyBbg|鄭心慈|這世界少不了你|
PZ3fKjHNVKY|盧廣仲|手機仔（二）|
gKD21PHATL0|懷秋|DELETE|
cSKEFc-4vZM|鐘昀呈|相信你自己|
piOv7qmPgbQ|浩角翔起|媽媽的菜|母子溫情版
Pt5H5790RUI|蘇珮卿|寧靜海|
dF4_k6IBwjo|胡鬧一番|趴下|
aZTFy05w2Rc|馬克 SAVAGE.M|大海|
uggHgFDD_-I|林逸欣|另一扇窗|
8xSTZ-LldW8|蔡宥綺 Patti|親愛的陌生人|小劇場三部曲
jmPyHo2rb_M|沈簡單|燭光俱樂部|
NK99fA6dTbk|馬曉安|早安！ mziboq su！|
icAzbYYma4c|陳楚生|再見|
SEpq-LiOMT8|A.SA 樂團|過客角色|
2PoDUqTJd3M|鐘昀呈|Good Night Girl|
riQDqL4EFPM|飛踢胖 FATTY|我的招待所|
0CMpGDfZv34|打幫你樂團|沿路|
KudL7V-9NDk|LUPA|蛙|
UHiZ_ZfEpyU|蘇珮卿|我們都是寂寞的|
8BXVikMQu08|夕暮水|希望你在|
MVantyH-SMs|孟祥威|人溺己溺|
kQ09gGSSAbM|艾文 IVAN|CUT IT|feat. 艾許
1Bs7OFPeKwY|陳飛宏|除濕機|
wrV1zSi3fe0|踩騎歌|身心靈不全|Street Voice 音樂小電影募集 第三名
B2L3vy3md6Q|Ń7ä|F33L1NG5|feat. 逃走鮑伯
klNe12b2Niw|夕暮水|夢|Lyrics Video
gMGLLC29O5E|陳飛宏|Fall in Love|
_Sv68D78ND0|林瑪黛|Please Come Home|短片《迷語》同名歌曲
6fqz9yIoQM8|陳飛宏|一個狗窩|
T3KUnL7khAU|南拳媽媽|奇蹟 Miracle|"""

AD = """aF2Ow7QEsP8|統一麥香|配大罐篇|
s7Vao61aufo|中租控股|在每個關鍵年代，給你關鍵力量|企業形象影片（結合 AI 製作片段）
LpsrGnZLKMk|福樂一番鮮|100 件最重要的小事篇|
A6wyT4teWM8|格上租車|On the Road 說走就走|形象廣告 MV
PaVrNUCfYHA|福樂一番鮮|更好篇|
3aHCylX2Du0|信義房屋|未來不一樣篇|2021 形象廣告「幸福是相信自己 相信未來」
e-NG23CR7mg|諾優能|爸爸的小情歌|王傳一 主演
xLVoPZMcfzk|一錠除|家 沒有距離 愛 沒有負擔|
14IQFvTreT0|台新法人金融|很小也能偉大 系列|關鍵篇・手術篇・飛機篇・極地篇
5xyhm2AKhVQ|味之素 烹大師|有一種味道叫做念念不忘|
nfEk_VcGQBo|三花棉業|爸爸的舊背心篇|因為在乎 所以付出
Vc1p5-C1uIs|三花棉業|媽媽的燉雞湯篇|因為在乎 所以付出
zhEafhxWeJk|自行車新文化基金會|左轉右轉停下來|自行車安全宣導 MV
ch2REWShhhc|台灣啤酒 金牌|2020 年度形象廣告|
PXIfQlRxTe4|海悅廣告｜璞真之道|定義奢華的人生態度|
cPGq_J35Now|台灣啤酒 微醺系列|夏密・春綠・秋柚|
dHoV6cxSAsw|Style 護脊椅|綁架篇|
oSUVzr143Ec|經典台灣啤酒|我的大人 WAY 談判篇|
gBU7yfUznv0|京盛宇|以禮相聚|
7XXdh9YMW4k|力增飲|雙效蛋白新品上市|
yjD3syVFr3Y|福樂頂級希臘式優酪|補給篇|
FpJC9Agdess|MASSE 瑪謝律動|彈力心肌律動椅|謝盈萱 主演
q7MEDyvc-DA|New Balance|5740 跨世玩色|
MOBi_aPZJDQ|Google Pixel 3 × PPAPER|靈光|Pixel 3 創作影片
pVtVDfZGHxU|Google Pixel 3|東區藝廊|
LO46BCPcN-I|佳格福樂|以愛灌鈣 CSR|
5EAz3-eztPg|Inspire Fitness|幸福的啟發|
Xm__sH2T_NE|Skyline Film|品牌形象影片|
Y6_A87HOHLo|碧桂園|火星篇|2019 金投賞「信任是金」品牌創意大賽 季軍
p5Uhb4xKZ_E|YAMAHA Force|電音篇|TVC
B-wc4W6GWa0|YAMAHA Limi|敢帥篇|TVC
Lt5HbuEpZQM|YAMAHA 勁戰|勁未來|廣告 MV（feat. 艾文）
L-d6PXm5g-w|好自在|少女口袋棉|
pMEYFT8xkfE|伏冒熱飲|喝它吧！揮別被感冒愛上的苦|
X-JoyOdaV4I|中華汽車 大菱利|大ㄟ篇|
7uc40x-m0lQ|中華汽車|我來篇|
mYq3ODLwXU4|亞太電信|魔速方塊 歐巴篇|
cpicZqEpI7Q|中華汽車|買床篇|
E85n7GjC9l8|雀巢|四分衛阿山 走過意外的旅程|品牌 MV"""

GAME = """bgs3pdwm5eM|神都夜行錄|別讓後悔，成為為時已晚的藉口|
78ztRidDrVY|夢幻誅仙手機版|她跟你一樣篇|
yBPx5VZEjJs|寒霜啟示錄 Whiteout Survival|繁中版主題曲|
H__nHAvncdQ|少年猛將傳|瘋狂歲月|鄭人碩 主演
oFjJK3hv0-4|創世破曉|法師篇|
kGW56milWtI|FINAL FANTASY 最終幻想：覺醒|正式開戰|
HV_eRkF2e8Q|全面屍控|末日指揮官|徐懷鈺 主演
csDLp5OjeeE|決戰！異世大唐|大唐 Send|遊戲主題曲 MV
uDfc02OVA8o|盜墓筆記|禁忌探險，生死同行|
wd2c6QcTJsQ|天使紀元|希望篇・降臨篇|安心亞 代言
NpRVmBN1eSE|三國雲夢錄|代言人 TVC|何潤東 主演
HVMOzJHtm7U|山海情緣|心動美女篇|
ZdU8yB0bLWU|神迹幻鏡|代言人形象廣告|
YkAk7LLD9VM|Efun 遊戲平台|沒抽到 SS 卡的超展開結局|
Wq9LFc0WkCg|龍之谷：無盡之戰|救援篇・思念篇・感動篇|
dc47V7GK-4c|奇蹟MU：跨時代|888 篇・Boss 篇|
hfA3hTlJdJ8|臥虎藏龍M|沒有高手何來江湖|
7t2f6IDbpG4|死神：羈絆之刃|宣言・友情・親情・曖昧|
DsDkoQI8-iA|天命三國志|形象廣告|
t9gU7TR_UoQ|奇蹟莊園|髮道篇|
7li4-uhg-sc|Dragonheir：龍息神寂|拼骰篇|"""

FILM = """XWsQX0B7lVw|玖壹壹|8+9|官方記錄短片
zkEzhWovcAU|丁噹|那些你和我的愛情故事|微電影
L8sE0uaQj60|林俊傑|我繼續 Eagle's Eye|微電影
-6F7_6BOUGI|張惠妹|分手票|ASMR MaXXX 演唱會前夜微電影
Y36TtbFHm0M|鞠婧禕|忘年|湖南衛視《幻樂之城》唱演作品
nESYzGH0o4k||迷語 Please Come Home|林瑪黛 奇幻音樂短片・溫貞菱 演出
7cuu4jjjzWI||CAN'T STOP|MOD 微電影百萬合作獎
ELad7LYiuMo|INF|觀落陰 Translate.|INF 2022 春夏概念影片"""

OTHER = """ux6nDQh-jIg|第 37 屆金曲獎|特別貢獻獎 林煌坤|典禮影片
6rBVb_c_NiI|Luxy Boyz|Ocean's 3 Opening Theme|早期作品"""

ROLE = {"sPdup528aHo": "執行導演", "6PUBlCbOd-8": "後期導演", "dWxQ4TuLl78": "與盧廣仲共同導演", "PZ3fKjHNVKY": "與盧廣仲共同導演"}


def piece(t):
    m = re.findall(r"([\u4e00-\u9fffA-Za-z0-9]{1,8}篇)", t)
    m = [x for x in m if x not in ("完整版篇",)]
    return m[-1] if m else None


def dlab(s):
    return f"{s} 秒" if s < 90 else f"{s // 60}:{s % 60:02d}"


def labels(w, b):
    vs = w.get("versions", [])
    if not vs:
        return [], None
    mp = piece(w["title"])
    out = []
    for v in vs:
        t = v["title"]
        p = piece(t)
        if "微電影" in t: lab = "微電影版"
        elif "Drama" in t: lab = "戲劇版"
        elif "Teaser" in t or "預告" in t: lab = "Teaser"
        elif "60秒MV" in t: lab = "60 秒版"
        elif p and p != mp: lab = p
        else: lab = dlab(v["dur"]) if v["dur"] else "其他版本"
        out.append({"id": v["id"], "label": lab, "dur": v["dur"]})
    seen = {}
    for o in out:
        seen[o["label"]] = seen.get(o["label"], 0) + 1
    for o in out:
        if seen[o["label"]] > 1 and o["dur"]:
            o["label"] = f'{o["label"]} {dlab(o["dur"])}' if not o["label"].endswith("秒") else o["label"]
    seen = {}
    for o in out:  # 仍重複者加序號
        k = o["label"]; seen[k] = seen.get(k, 0) + 1
        if seen[k] > 1: o["label"] = f"{k}（{seen[k]}）"
    if mp and any(o["label"].endswith("篇") for o in out): main = mp
    elif all(w["dur"] >= o["dur"] for o in out): main = "完整版"
    else: main = dlab(w["dur"]) if w["dur"] else "正片"
    if w["cat"] in ("mv", "film") and main == "完整版": main = "正片"
    out = [o for o in out if o["id"] not in DROPV]
    for o in out:
        o["label"] = VLAB.get(o["id"], o["label"])
    main = MAINLAB.get(w["id"], main)
    return out, main


MAINLAB = {"A6wyT4teWM8": "MV 版", "Lt5HbuEpZQM": "MV 版", "EDLq7II5esY": "導演版", "XbUTw50yRiE": "導演版", "cPGq_J35Now": "夏密篇",
           "xLVoPZMcfzk": "家 沒有距離", "bgs3pdwm5eM": "別讓後悔", "Style": ""}
VLAB = {"TdqlocTTi3w": "20 秒", "trL4WMeuvI8": "秋柚篇", "QUqA3rD5c-g": "春綠篇", "MfYoHhXW2Yo": "醫療照護", "wlCGSHc7xTY": "教養練習",
        "6-GWtH2EBHg": "開啟信任", "EQApJzGT2jg": "每個執念"}
DROPV = {"v0I6-XVv8qQ"}

recs = []
for cat, block in (("mv", MV), ("ad", AD), ("game", GAME), ("film", FILM), ("other", OTHER)):
    for line in block.strip().splitlines():
        vid, a, b, note = (line.split("|") + [""] * 4)[:4]
        w = W[vid]
        assert w["cat"] not in ("alt", "drop"), (vid, w["cat"])
        w["_used"] = True
        if cat == "mv":
            title = f"{a}〈{b}〉"
        elif cat == "film":
            title = f"{a}《{b}》" if a else f"《{b}》"
        else:
            title = f"{a}｜{b}"
        vers, mainlab = labels(w, b)
        recs.append({"id": vid, "cat": cat, "title": title, "a": a, "b": b, "note": note.strip(),
                     "role": ROLE.get(vid, "導演"), "year": int(w["date"][:4]), "date": w["date"],
                     "dur": w["dur"], "views": w["views_total"], "versions": vers, "main": mainlab})

missing = [w["id"] for w in W.values() if w["cat"] in ("mv", "cf", "game", "film", "other") and not w.get("_used")]
print("unlabeled main entries:", missing)
recs.sort(key=lambda r: (-r["year"], r["date"]), reverse=False)
recs.sort(key=lambda r: r["date"], reverse=True)
json.dump(recs, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
from collections import Counter
print(Counter(r["cat"] for r in recs), "works:", len(recs), "views:", sum(r["views"] for r in recs))
print("artists:", len({r["a"] for r in recs if r["cat"] == "mv"}))
for r in recs:
    if r["versions"]:
        print(r["title"], "→", r["main"], "|", ", ".join(f"{v['label']}" for v in r["versions"]))
