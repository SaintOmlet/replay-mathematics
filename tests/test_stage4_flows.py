"""Public HTTP acceptance of every family added during continuous stage four."""
import http.client
import json
import tempfile
import threading
import unittest
from unittest.mock import patch
from backend import line_stage4,numeric_stage4,curve_curriculum,figure_stage4,radical_curriculum,algebra_stage4,polygon_symmetry,statistics_stage4,irrational_curriculum,proof_and_models,geometry_concepts_stage4,text_models_stage4,nonlinear_systems_stage4,triangle_constructions,calculator_stage4,geometric_probability_stage4,vector_geometry_stage4,plane_regions_stage4,triangle_similarity_stage4,right_triangle_stage4,unit_circle_stage4, trig_properties_stage4, regular_polygon_stage4, trig_identities_curriculum, triangle_circle_stage4, geometry_logic_stage4, triangle_solver_stage4, geometry_congruence_proofs, induction_extended_curriculum, incidence_stage4, circle_regions_stage4, triangle_centers_stage4, layoff_stage4, vector_proof_curriculum, polygon_draw_stage4, geometry_triangle_properties, geometry_quadrilateral_proofs, locus_certificates, geometry_parallel_proofs, perpendicular_stage4, figure_motion_stage4, circle_derivation_stage4, proportional_certificates, geometry_metric_curriculum, triangle_model_stage4, center_concurrency_stage4, geometry_similarity_foundations, area_dissection_stage4, right_triangle_properties, compass_curriculum, compass_applications, compass_polygons, geometry_order_proofs, circle_theorems_stage4, regular_polygon_proof_stage4, polygon_angle_stage4, triangle_congruence_foundations_stage4, vector_authored_stage4, compass_division_program, pitot_converse_stage4
from backend.curriculum import generate,TOPIC_BY_ID
from backend.server import AppServer
from backend.storage import StudyStore

MODULES=(line_stage4,numeric_stage4,curve_curriculum,figure_stage4,radical_curriculum,algebra_stage4,polygon_symmetry,statistics_stage4,irrational_curriculum,proof_and_models,geometry_concepts_stage4,text_models_stage4,nonlinear_systems_stage4,triangle_constructions,calculator_stage4,geometric_probability_stage4,vector_geometry_stage4,plane_regions_stage4,triangle_similarity_stage4,right_triangle_stage4,unit_circle_stage4, trig_properties_stage4, regular_polygon_stage4, trig_identities_curriculum, triangle_circle_stage4, geometry_logic_stage4, triangle_solver_stage4, geometry_congruence_proofs, induction_extended_curriculum, incidence_stage4, circle_regions_stage4, triangle_centers_stage4, layoff_stage4, vector_proof_curriculum, polygon_draw_stage4, geometry_triangle_properties, geometry_quadrilateral_proofs, locus_certificates, geometry_parallel_proofs, perpendicular_stage4, figure_motion_stage4, circle_derivation_stage4, proportional_certificates, geometry_metric_curriculum, triangle_model_stage4, center_concurrency_stage4, geometry_similarity_foundations, area_dissection_stage4, right_triangle_properties, compass_curriculum, compass_applications, compass_polygons, geometry_order_proofs, circle_theorems_stage4, regular_polygon_proof_stage4, polygon_angle_stage4, triangle_congruence_foundations_stage4, vector_authored_stage4, compass_division_program, pitot_converse_stage4)

class Stage4Flows(unittest.TestCase):
    def test_every_family_is_publicly_solvable_and_results_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            store=StudyStore(directory)
            server=AppServer(('127.0.0.1',0),store)
            worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            def call(path,data=None):
                connection=http.client.HTTPConnection(*server.server_address,timeout=10)
                try:
                    connection.request('POST' if data is not None else 'GET',path,json.dumps(data) if data is not None else None,{'Content-Type':'application/json'})
                    result=connection.getresponse();raw=result.read()
                    self.assertEqual(result.status,200,raw)
                    return json.loads(raw)
                finally:connection.close()
            try:
                for module in MODULES:
                    for topic in module.TOPICS:
                        key=topic['id']
                        self.assertIn(key,TOPIC_BY_ID)
                        self.assertGreaterEqual(len(call('/api/lessons/'+key)['examples']),2)
                        for family in range(TOPIC_BY_ID[key]['families']):
                            seed=family*100+56
                            with self.subTest(topic=key,seed=seed):
                                expected=generate(key,seed)
                                with patch.object(store,'select_questions',return_value=[[key,seed]]):
                                    test=call('/api/sessions',{'mode':'test','topics':[key],'count':1,'secondsPerQuestion':None})
                                self.assertNotIn('answer',test['question']);self.assertNotIn('solution',test['question'])
                                self.assertEqual(test['question']['response'],expected['response'])
                                done=call('/api/sessions/'+test['id']+'/answer',{'index':0,'answer':expected['answer']})
                                self.assertTrue(done['finished']);self.assertEqual(done['correct'],1)
                                restored=StudyStore(directory).access(test['id'])
                                self.assertEqual(done['results'],restored['results'])
                                self.assertTrue(done['results'][0]['solution'])
            finally:
                server.shutdown();worker.join(timeout=5);server.server_close()

if __name__=='__main__':unittest.main()
