# -*- coding: utf-8 -*-
"""第二、三集分镜生成脚本的公共部分（一次性工具，生成后以 shots/episode{N}.json 为准）"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def L(who, text, emotion=None, tone=None, kind="", **kw):
    d = {"who": who, "kind": kind, "text": text}
    if emotion:
        d["emotion"] = emotion
    if tone:
        d["tone"] = tone
    d.update(kw)
    return d


def inner(text, emotion="sad", **kw):
    return L("张晓婷", text, emotion, kind="内心", **kw)


def off(who, text, emotion=None, tone=None, **kw):
    return L(who, text, emotion, tone, kind="画外", **kw)


def post(who, text, emotion="calm", tone=None, kind="", **kw):
    """后期配音的台词（变体台词、旁白等）：不交给 H3，镜头里不出现说话人的嘴"""
    return L(who, text, emotion, tone, kind=kind, dub="post", **kw)


def ref(frm, desc, **kw):
    return dict({"from": frm, "desc": desc}, **kw)


class Ep:
    def __init__(self, n):
        self.n = n
        self.shots = []
        self._clock = {}

    def h3(self, sid, node, seg, dur, look, chars, scene, camera, lines=None, audio=None, **kw):
        """H3 镜头。默认音画同出（环境声一起生成）；audio 里写了动作声就连同交给 H3"""
        s = {"id": f"ep{self.n}_{sid}", "node": node, "segment": seg, "time": self._t(node, dur), "duration": dur,
             "type": "h3", "look": look, "native_audio": True}
        if audio:
            s["native_sfx"] = True
        s["characters"] = chars
        s.update(kw)
        s["scene"] = scene
        s["camera"] = camera
        s["lines"] = lines or []
        s["audio"] = audio
        s.setdefault("subtitle", None)
        self.shots.append(s)
        return s

    def post(self, sid, node, seg, dur, lines=None, scene="", audio=None, subtitle=None, **kw):
        s = {"id": f"ep{self.n}_{sid}", "node": node, "segment": seg, "time": self._t(node, dur), "duration": dur,
             "type": "post", "look": None, "characters": []}
        s.update(kw)
        s["scene"] = scene
        s["lines"] = lines or []
        s["audio"] = audio
        s["subtitle"] = subtitle
        self.shots.append(s)
        return s

    def _t(self, node, dur):
        t = self._clock.get(node, 0)
        self._clock[node] = t + dur
        return f"{t // 60}:{t % 60:02d}"

    def save(self):
        out = ROOT / "scripts" / "shots" / f"episode{self.n}.json"
        out.write_text(json.dumps(self.shots, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"episode{self.n}.json：{len(self.shots)} 镜，"
              f"H3 {sum(1 for s in self.shots if s['type'] == 'h3')} 镜 {sum(s['duration'] for s in self.shots if s['type'] == 'h3')} 秒")


# ——— 共用场景（同一场戏的陈设写同一套，避免 H3 自己换地方）———
HOME = "老旧小区的两居室，米黄色旧墙面，深棕色旧布艺沙发，木框玻璃茶几，暖黄的落地灯"
LIU = "老旧小区刘阿姨家的客厅：浅米色墙面，旧布艺沙发上盖着钩花沙发巾，矮柜上放着一台白色业务终端、几根网线和一个老式相框，窗台养着一盆绿萝，白天阳光明亮"
STREET = "上午的老城区社区街道：两三层的旧楼，沿街是小卖部、早餐店和修车铺，楼上阳台晾着衣服，路边停着几辆电动车，天色微阴"
DINE = "街边小饭馆的包间：一张铺着白色桌布的大圆桌，桌上摆满红烧鱼、炒青菜、凉拌黄瓜等家常菜；酒类只有同一种透明白酒，统一装在透明小白酒杯里，桌上没有啤酒、没有黄色或琥珀色饮品；墙上挂着一幅旧山水画，暖白顶灯，窗外是夜色里的街灯"
NIGHT_ST = "夜晚的街边，小饭馆门口亮着暖红色的灯光（招牌上没有可读文字），路边停着几辆车，其中有张晓婷那辆白色旧小轿车"
CAR_IN = "白色旧小轿车的驾驶座，仪表盘亮着微弱的蓝光，挡风玻璃外是饭馆门口暖红的灯光"
ROAD = "夜间的城市支路，路灯昏黄，路口摆着橙色锥桶，红蓝警灯在夜色里闪烁"
DISC = "分公司的谈话室：浅灰色墙面，一张浅木色长桌，桌上摊着文件夹和材料、放着一杯水，窗户装着白色百叶窗，白色日光灯，墙上没有任何牌匾和文字"
OFFICE = "下午的营业部办公区：一排排浅灰色工位隔板，桌上有电脑显示器、文件夹、绿萝和水杯，阳光从百叶窗斜照进来"
PHONE_TOP = "家里深色木餐桌桌面的正上方垂直俯拍特写，夜晚，一盏暖黄台灯的光落在桌面一角：一部黑色手机竖着、屏幕朝上平放在桌面正中，手机旁边有一只喝了一半的玻璃杯和一叠打印的账单"
STUDY = "夜晚家里的书桌，只开着一盏暖黄的台灯，桌上放着一台银色笔记本电脑、一个保温杯和几本文件夹"
POLICE_UNI = "深蓝色制服（衣服上没有任何可读文字、数字和徽章）"

# ——— 第三集新增场景 ———
MEET = "周一早上的片区办公室小会议室，米色窗帘、窗外阴天的灰白天光、立式空调柜机，日光灯冷白，会议桌上散着笔记本电脑、文件夹和保温杯"
MGR_OFFICE = "片区经理的办公室：一张深色办公桌，桌上有电脑显示器、文件夹和一个保温杯，身后是一排灰色文件柜和一盆绿植，窗户透进阴天的灰白光，日光灯冷白"
BUS_STOP = "清晨的公交站台：灰蓝色的天色，站台玻璃上有水汽，路边是行道树，远处有一辆公交车缓缓驶来，站台上有几个上班族低头看手机"
CAR_DUST = "清晨的老旧小区：楼下停着张晓婷那辆白色旧小轿车，车身上落了一层薄灰，挡风玻璃上有几片落叶，晨光斜照，周围没有人"
POLICE_ROOM = "派出所的询问室：浅灰色墙面，一张灰色金属长桌，两把椅子，桌上有一盏台灯和一叠材料，墙边有一块不透明的白色灯箱，白色日光灯，房间安静压抑"
INTERROG = "派出所的审讯室：浅灰色墙面，一把固定在地上的金属审讯椅，椅子前有一块金属横板，一盏冷白的吊灯从头顶照下来，没有窗户"
COURT = "法庭：浅木色的审判席高出地面，后墙是一整面浅木色壁板（上面没有任何可读文字和徽章），被告席在审判席正前方，旁听席在后方，白色顶灯，气氛庄重"
COURT_DOOR = "法院门口：几级灰白色的石头台阶，台阶上方是一排灰色石柱（上面没有任何可读文字），阴天，天空灰白，风吹动台阶旁的树叶"
HOSP = "深夜的医院走廊：浅绿色墙面，一排蓝色塑料座椅，天花板上冷白的日光灯，远处有护士站的灯光，地面反光"
POLICE_OFFICE = "深夜的派出所办公室：浅灰色墙面，一张灰色办公桌，桌上有台灯、文件夹和一杯水，墙边有一排铁皮文件柜，白色日光灯"
BACKOFFICE = "公司后台录入岗：远离窗口的角落，一排灰色工位，只有一盏日光灯亮着，桌上堆着纸质表格和文件，墙角有一盆落了灰的绿萝，光线灰暗"
GATE = "分公司办公楼门口：灰白色的大楼，玻璃旋转门，几级台阶，傍晚的天空泛着橙灰色的暖光，门口停着几辆电动车，下班的人陆续走出大楼"
CORR = "办公楼走廊：浅灰色地砖、白墙，墙边有绿植和饮水机，走廊尽头的大窗透进阴天的白光"
