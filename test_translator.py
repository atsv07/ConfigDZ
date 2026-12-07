import unittest
from translator import ConfigTranslator

class TestTranslator(unittest.TestCase):
    def setUp(self):
        self.translator = ConfigTranslator()

    def test_comments_and_numbers(self):
        input_text = """
        #[
        Это комментарий
        ]#
        Key1 123
        Key2 'Строка'
        """
        expected_yaml = "Key1: 123\nKey2: Строка\n"
        self.assertEqual(self.translator.translate(input_text), expected_yaml)

    def test_arrays(self):
        input_text = """
        MyArray array( 1, 2, 'text', 4 )
        """
        expected_yaml = "MyArray:\n- 1\n- 2\n- text\n- 4\n"
        self.assertEqual(self.translator.translate(input_text), expected_yaml)

    def test_constants(self):
        input_text = """
        (def PI 3)
        (def NAME 'Ivan')
        Value1 PI
        Value2 NAME
        """
        expected_yaml = "Value1: 3\nValue2: Ivan\n"
        self.assertEqual(self.translator.translate(input_text), expected_yaml)

    def test_postfix_eval(self):
        input_text = """
        (def A 10)
        Res1 ^{ A 5 + }
        Res2 ^{ 10 2 - }
        Res3 ^{ 5 8 min }
        """
        expected_yaml = "Res1: 15\nRes2: 8\nRes3: 5\n"
        self.assertEqual(self.translator.translate(input_text), expected_yaml)

if __name__ == '__main__':
    unittest.main()