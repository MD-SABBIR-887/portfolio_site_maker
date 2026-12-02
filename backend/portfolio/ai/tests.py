from unittest.mock import patch

from django.test import SimpleTestCase

from ai import generators
from ai.client import AIBadResponse

RAW = {
    'basics': {'name': 'Jane Doe', 'avatar_asset_id': 3},
    'projects': [{'name': 'Budget Buddy', 'link': 'https://bb.example', 'repo': '', 'image_asset_id': 7}],
    'contact': {'email': 'jane@example.com', 'socials': [{'platform': 'github', 'url': 'https://github.com/jane'}]},
}


class GeneratorTests(SimpleTestCase):
    @patch('ai.generators.generate_json')
    def test_retries_once_with_validation_error_then_succeeds(self, gen):
        gen.side_effect = [{'name': 'Jane'}, {'name': 'Jane', 'headline': 'Dev'}]
        content = generators.generate_section('hero', RAW)
        self.assertEqual(gen.call_count, 2)
        self.assertIn("'headline' is a required property", gen.call_args_list[1].args[1])
        self.assertEqual(content['headline'], 'Dev')

    @patch('ai.generators.generate_json', return_value={'name': 'Jane'})
    def test_gives_up_after_second_invalid_answer(self, gen):
        with self.assertRaises(AIBadResponse):
            generators.generate_section('hero', RAW)
        self.assertEqual(gen.call_count, 2)

    @patch('ai.generators.generate_json')
    def test_user_facts_override_model_output(self, gen):
        gen.return_value = {'name': 'J. Doe', 'headline': 'Dev', 'avatar_asset_id': 99}
        hero = generators.generate_section('hero', RAW)
        self.assertEqual((hero['name'], hero['avatar_asset_id']), ('Jane Doe', 3))

        gen.return_value = {'heading': 'Hi', 'email': 'fake@x.com',
                            'socials': [{'platform': 'x', 'url': 'https://invented'}]}
        contact = generators.generate_section('contact', RAW)
        self.assertEqual(contact['email'], 'jane@example.com')
        self.assertEqual(contact['socials'], RAW['contact']['socials'])

        gen.return_value = {'items': [{'title': 'budget buddy', 'links': {'live': 'https://made-up'}}]}
        item = generators.generate_section('projects', RAW)['items'][0]
        self.assertEqual(item['links'], {'live': 'https://bb.example'})
        self.assertEqual(item['image_asset_id'], 7)
