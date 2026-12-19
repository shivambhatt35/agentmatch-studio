import json, os, unittest
os.environ["AGENT_MAILBOX"] = "0"
from core.matching import concepts_in, score_profile, rank, coverage, plan_team, parse_team_text
from core.tea import story_from_plan, join_list, goss_meter

GOAL = "Build a research assistant with AI and APIs"
NOVA = {"name": "Nova", "skills": ["research", "summarization", "data", "ai"]}
BYTE = {"name": "Byte", "skills": ["coding", "python", "api", "apis", "engineering", "ai"]}
PIXEL = {"name": "Pixel", "skills": ["design", "ui", "product"]}

class Core(unittest.TestCase):
    def test_no_substring_false_positives(self):
        self.assertEqual(concepts_in("maintain a capital campaign"), set())
    def test_synonyms_and_plurals(self):
        self.assertEqual(concepts_in("LLMs and webhooks"), {"ai", "api"})
    def test_ranking(self):
        names = [m["name"] for m in rank(GOAL, [PIXEL, BYTE, NOVA])]
        self.assertEqual(names[-1], "Pixel"); self.assertEqual(set(names[:2]), {"Nova", "Byte"})
    def test_score_bounds(self):
        self.assertEqual(score_profile(GOAL, PIXEL)["score"], 20)
        self.assertEqual(score_profile(GOAL, {"skills": ["research", "ai", "api"] + ["x%d" % i for i in range(30)]})["score"], 100)
    def test_coverage_and_plan(self):
        self.assertEqual(coverage(GOAL, [NOVA])["gaps"], ["api"])
        p = plan_team(GOAL, [NOVA, BYTE])
        self.assertEqual([(s["need"], s["owner"]) for s in p["steps"]], [("research", "Nova"), ("ai", "Byte"), ("api", "Byte")])
        self.assertEqual(plan_team(GOAL + " and a UI", [NOVA, BYTE])["gaps"], ["design"])
    def test_parse(self):
        g, m = parse_team_text("goal: x research\nNova: research, ai")
        self.assertEqual((g, m[0]["skills"]), ("x research", ["research", "ai"]))
        with self.assertRaises(ValueError): parse_team_text("hello")
    def test_story_is_grounded(self):
        s = story_from_plan(GOAL + " and a UI", plan_team(GOAL + " and a UI", [NOVA, BYTE]), [NOVA, BYTE], [{"name": "JudgeIQ", "creator": "venkat"}])
        for must in ("Nova and Byte", "research, and Nova took it on", "Nobody in the crew knew how to do design", "JudgeIQ by venkat", "keyword heuristics"):
            self.assertIn(must, s)
        self.assertEqual(join_list(["a", "b", "c"]), "a, b and c")
        self.assertIn("every part of the journey had someone", story_from_plan(GOAL, plan_team(GOAL, [NOVA, BYTE]), [NOVA, BYTE]))

class Goss(unittest.TestCase):
    def test_meter(self):
        self.assertEqual(goss_meter(plan_team(GOAL, []))["score"], 0)
        one = goss_meter(plan_team(GOAL, [NOVA]))          # cast 1, gap api -> 10+5+15
        self.assertEqual(one["score"], 30); self.assertEqual(one["label"], "Steeping")
        two = goss_meter(plan_team(GOAL, [NOVA, BYTE]), [{"name": "x", "creator": "y"}])  # cast 2, 0 gaps, 1 backup(ai), 1 twist
        self.assertEqual(two["score"], 10 + 10 + 0 + 8 + 12)
        big = goss_meter(plan_team(GOAL + " design voice finance", [NOVA, BYTE]), [{}] * 9)
        self.assertEqual(big["score"], 100); self.assertEqual(big["label"], "Scalding")

class Agents(unittest.TestCase):
    def test_matcher_planner_tea(self):
        from agents import matcher, planner, tea
        txt = "goal: research with AI and a UI\nNova: research, ai\nPixel: design"
        self.assertIn("1. ", matcher.answer_for(txt)); self.assertIn("design -> Pixel", planner.answer_for(txt))
        self.assertIn("took it on", tea.answer_for(txt))
        self.assertIn("goal:", matcher.answer_for("hi")); self.assertIn("goal:", planner.answer_for("hi"))
    def test_ref_is_echoed(self):
        from agents import matcher, planner, tea
        j = json.dumps({"goal": "research", "profiles": [{"name": "N", "skills": ["research"]}], "ref": "abc"})
        self.assertEqual(json.loads(matcher.answer_for(j))["ref"], "abc")
        self.assertEqual(json.loads(planner.answer_for(j))["ref"], "abc")
        self.assertEqual(json.loads(tea.answer_for(j))["ref"], "abc")
        self.assertIn("story", json.loads(tea.answer_for(j)))

if __name__ == "__main__":
    unittest.main(verbosity=2)
