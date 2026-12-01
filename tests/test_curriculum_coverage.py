"""Reviewed evidence updates must not rewrite unrelated goal assertions."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from audit import curriculum_coverage as coverage


class CoverageUpdates(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root=Path(self.folder.name)
        self.original={name:(coverage.ROOT/name).read_text(encoding='utf-8')
                       for name in ('algebra.md','geometry.md')}
        for name,text in self.original.items():
            (self.root/name).write_text(text,encoding='utf-8')

    def test_only_reviewed_circle_rows_change_with_explicit_date(self):
        selected={('geometry','8.1.3.17'),('geometry','8.1.3.18')}
        with patch.object(coverage,'ROOT',self.root):
            result=coverage.collect(True,selected,'2026-12-01')
        self.assertEqual((self.root/'algebra.md').read_text(encoding='utf-8'),self.original['algebra.md'])
        before={cells[1]:cells for _,cells in coverage.rows(self.original['geometry.md'])}
        after={cells[1]:cells for _,cells in coverage.rows((self.root/'geometry.md').read_text(encoding='utf-8'))}
        self.assertEqual(before.keys(),after.keys())
        for code,cells in after.items():
            if ('geometry',code) in selected:
                self.assertEqual(cells[4],'F')
                self.assertIn('g8-circle-equations-construction',cells[5])
            else:
                self.assertEqual(cells,before[code])
        self.assertEqual(len(result),262)
        self.assertIn('2026-12-01',(self.root/'geometry.md').read_text(encoding='utf-8'))

    def test_invalid_goal_or_date_cannot_partly_write_matrices(self):
        for selected,day in (({('geometry','8.1.3.999')},'2026-12-01'),
                             ({('geometry','8.1.3.18')},'not-a-date')):
            with self.subTest(selected=selected,day=day),patch.object(coverage,'ROOT',self.root):
                with self.assertRaises((AssertionError,ValueError)):
                    coverage.collect(True,selected,day)
            for name,text in self.original.items():
                self.assertEqual((self.root/name).read_text(encoding='utf-8'),text)

    def test_absolute_value_in_evidence_cannot_break_markdown_matrix(self):
        item={'subject':'geometry','code':'9.1.4.11','topic':'g9-whole-figure-transformations','status':'F','evidence':'Cases |t|=1 are reviewed.'}
        with patch.object(coverage,'ROOT',self.root),patch.object(coverage.figure_stage4,'GOAL_EVIDENCE',[item]):
            coverage.collect(True,{('geometry','9.1.4.11')},'2026-12-01')
            result=coverage.collect(False)
        self.assertEqual(len(result),262)
        reviewed=next(row for row in result if row['subject']=='geometry' and row['code']=='9.1.4.11')
        self.assertIn('∣t∣',reviewed['evidence'])

    def test_only_reviewed_function_rows_change(self):
        selected={('algebra',code) for code in ('7.4.1.1','7.4.1.2','7.4.1.3')}
        with patch.object(coverage,'ROOT',self.root):
            result=coverage.collect(True,selected,'2026-12-01')
        self.assertEqual((self.root/'geometry.md').read_text(encoding='utf-8'),self.original['geometry.md'])
        before={cells[1]:cells for _,cells in coverage.rows(self.original['algebra.md'])}
        after={cells[1]:cells for _,cells in coverage.rows((self.root/'algebra.md').read_text(encoding='utf-8'))}
        for code,cells in after.items():
            if ('algebra',code) in selected:
                self.assertEqual(cells[4],'F')
                self.assertIn('g7-function-representations',cells[5])
            else:
                self.assertEqual(cells,before[code])
        self.assertEqual(len(result),262)


if __name__=='__main__':
    unittest.main()
