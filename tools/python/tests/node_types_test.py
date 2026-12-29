import unittest

import sadface as sf


class TestNodeTypes(unittest.TestCase):
    def setUp(self):
        self.doc = sf.initialise()
        self.addCleanup(sf.reset)

    def test_generated_argument_and_conflict(self):
        sf.build_argument(con_text="It is raining", prem_text=["The street is wet"])
        sf.build_disagreement(arg_text="It is raining", disagreement_text="It is dry")

        self.assertEqual(sf.verify(), (True, []))
        self.assertEqual(sf.verify(sf.export_json()), (True, []))

    def test_legacy_scheme(self):
        self.doc["nodes"].append({"id": sf.new_uuid(), "type": "scheme", "name": "support"})
        self.assertEqual(sf.verify(self.doc), (True, []))

    def test_required_string_fields(self):
        for kind in ("atom", "scheme", "inference", "conflict"):
            field = "text" if kind == "atom" else "name"
            node = {"id": sf.new_uuid(), "type": kind}
            if kind == "atom":
                node["sources"] = []
            self.doc["nodes"] = [node]
            for case in ("missing", "non-string"):
                with self.subTest(kind=kind, case=case):
                    if case == "non-string":
                        node[field] = 42
                    valid, problems = sf.verify(self.doc)
                    self.assertFalse(valid)
                    self.assertEqual(len(problems), 1)
                    self.assertIn(field, problems[0])

    def test_unknown_node_type(self):
        self.doc["nodes"].append({"id": sf.new_uuid(), "type": "unknown"})
        valid, problems = sf.verify(self.doc)
        self.assertFalse(valid)
        self.assertIn("not of supported SADFace node type", problems[0])
