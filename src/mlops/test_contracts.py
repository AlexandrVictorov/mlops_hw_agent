import unittest
from mlops.agent import MODELS
from mlops.retrieval import embed
class Contracts(unittest.TestCase):
    def test_embedding(self):self.assertEqual(embed('тест'),embed('тест'))
    def test_extra(self):
        with self.assertRaises(ValueError):MODELS['get_account'].model_validate({'section':'summary','user_id':'boris'})
    def test_missing(self):
        with self.assertRaises(ValueError):MODELS['get_ticket'].model_validate({})
