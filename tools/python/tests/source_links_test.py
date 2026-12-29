import json
import unittest
from copy import deepcopy

import sadface as sf


class TestSourceLinks(unittest.TestCase):
    def setUp(self):
        self.addCleanup(sf.reset)
        self.doc = sf.initialise()
        self.atom = sf.add_atom("The library opens early.")
        self.resource = sf.add_resource("Open from nine.")
        self.rid = self.resource["id"]

    def test_add_source_requires_an_atom_and_an_existing_resource(self):
        other = sf.add_inference("support")
        for atom_id, resource_id in [(self.atom["id"], sf.new_uuid()),
                                     (sf.new_uuid(), self.rid),
                                     (other["id"], self.rid)]:
            with self.subTest(atom_id=atom_id, resource_id=resource_id):
                with self.assertRaises(ValueError):
                    sf.add_source(atom_id, resource_id, "nine", 10, 4)
        self.assertEqual([], self.atom["sources"])

    def test_resource_must_be_unlinked_from_every_atom_before_deletion(self):
        other = sf.add_atom("The library is open.")
        sf.add_source(self.atom["id"], self.rid, "nine", 10, 4)
        sf.add_source(self.atom["id"], self.rid, "from", 5, 4)
        sf.add_source(other["id"], self.rid, "Open", 0, 4)
        sf.set_atom_text(self.atom["id"], "Opening time is nine.")
        unused = sf.add_resource("Holiday hours")
        sf.delete_resource(unused["id"])
        self.assertEqual((True, []), sf.verify())

        before = deepcopy(self.doc)
        with self.assertRaises(ValueError) as error:
            sf.delete_resource(self.rid)
        self.assertIn(self.atom["id"], str(error.exception))
        self.assertIn(other["id"], str(error.exception))
        self.assertEqual(before, self.doc)

        sf.delete_atom(other["id"])
        sf.delete_source(self.atom["id"], self.rid)
        with self.assertRaises(ValueError):
            sf.delete_resource(self.rid)
        sf.delete_source(self.atom["id"], self.rid)
        sf.delete_resource(self.rid)
        self.assertEqual([], self.doc["resources"])
        self.assertEqual((True, []), sf.verify())

    def test_verify_resolves_sources_in_the_supplied_document(self):
        sf.add_source(self.atom["id"], self.rid, "nine", 10, 4)
        incoming = deepcopy(self.doc)
        incoming["resources"].clear()
        valid, problems = sf.verify(incoming)
        self.assertFalse(valid)
        self.assertIn("nodes[0].sources[0].resource_id", problems[0])
        self.assertIn(self.rid, problems[0])
        self.assertEqual((False, ", ".join(problems)),
                         sf.verify(json.dumps(incoming), as_string=True))
        self.assertEqual((True, []), sf.verify())

    def test_duplicate_resource_ids_are_ambiguous(self):
        sf.add_source(self.atom["id"], self.rid, "nine", 10, 4)
        self.doc["resources"].append(deepcopy(self.resource))
        valid, problems = sf.verify()
        self.assertFalse(valid)
        self.assertIn("resources[1].id", problems[0])
        self.assertIn("nodes[0].sources[0].resource_id", problems[1])
        with self.assertRaises(ValueError):
            sf.add_source(self.atom["id"], self.rid, "Open", 0, 4)
        self.atom["sources"].clear()
        with self.assertRaises(ValueError):
            sf.delete_resource(self.rid)

    def test_malformed_links_report_their_location(self):
        for sources in (None, {}, [None], [{}], [{"resource_id": []}]):
            with self.subTest(sources=sources):
                self.atom["sources"] = sources
                valid, problems = sf.verify()
                self.assertFalse(valid)
                self.assertIn("nodes[0].sources", problems[0])

    def test_resource_requires_an_id(self):
        del self.resource["id"]
        valid, problems = sf.verify()
        self.assertFalse(valid)
        self.assertIn("resources[0].id", problems[0])
