import unittest

from pydantic import TypeAdapter, ValidationError

from teamstorm.models.enums import AttributeType
from teamstorm.models.workitems_attributes_update import (
    UpdateDateFieldRequestBody,
    UpdateLinkFieldRequestBody,
    UpdateNumberFieldRequestBody,
    UpdateTagFieldRequestBody,
    UpdateTimeFieldRequestBody,
    UpdateUniSelectFieldRequestBody,
    UpdateUniStringFieldRequestBody,
    UpdateUserFieldRequestBody,
    UpdateWorkitemAttributeRequestBody,
)


class WorkitemAttributeUpdateModelsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.adapter = TypeAdapter(UpdateWorkitemAttributeRequestBody)

    def test_discriminator_parses_all_variants(self) -> None:
        cases = [
            ({"type": "UniString", "value": "abc"}, UpdateUniStringFieldRequestBody),
            ({"type": "Link", "value": "https://example.com"}, UpdateLinkFieldRequestBody),
            ({"type": "Number", "value": 1.5}, UpdateNumberFieldRequestBody),
            ({"type": "Date", "value": "2026-03-17T10:00:00Z"}, UpdateDateFieldRequestBody),
            ({"type": "UniSelect", "value": "opt-1"}, UpdateUniSelectFieldRequestBody),
            ({"type": "Tag", "value": ["a", "b"]}, UpdateTagFieldRequestBody),
            (
                {"type": "User", "value": {"id": None, "userName": "john"}},
                UpdateUserFieldRequestBody,
            ),
            ({"type": "TimeDuration", "value": 120}, UpdateTimeFieldRequestBody),
        ]

        for payload, expected_cls in cases:
            with self.subTest(payload=payload["type"]):
                parsed = self.adapter.validate_python(payload)
                self.assertIsInstance(parsed, expected_cls)

    def test_nullable_values_are_allowed(self) -> None:
        parsed = self.adapter.validate_python({"type": "Tag", "value": None})
        self.assertIsNone(parsed.value)

        user = self.adapter.validate_python({"type": "User", "value": {"userName": "anna"}})
        self.assertEqual("anna", user.value.user_name)
        self.assertIn("userName", user.model_dump()["value"])

    def test_concrete_models_require_type_and_value_keys(self) -> None:
        with self.assertRaises(ValidationError):
            UpdateUniStringFieldRequestBody.model_validate({"value": "x"})

        with self.assertRaises(ValidationError):
            UpdateUniStringFieldRequestBody.model_validate({"type": "UniString"})

    def test_model_dump_uses_aliases(self) -> None:
        model = UpdateUserFieldRequestBody.model_validate({"type": AttributeType.User, "value": {"userName": "mike"}})
        dumped = model.model_dump()
        self.assertEqual("User", dumped["type"])
        self.assertEqual("mike", dumped["value"]["userName"])

    def test_extra_fields_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.adapter.validate_python({"type": "Number", "value": 1, "extra": True})

    def test_link_variant_clears_with_null_and_enforces_max_length(self) -> None:
        cleared = self.adapter.validate_python({"type": "Link", "value": None})
        self.assertIsInstance(cleared, UpdateLinkFieldRequestBody)
        self.assertIsNone(cleared.value)
        self.assertEqual({"type": "Link", "value": None}, cleared.model_dump(exclude_none=False))

        self.adapter.validate_python({"type": "Link", "value": "h" * 2048})
        with self.assertRaises(ValidationError):
            self.adapter.validate_python({"type": "Link", "value": "h" * 2049})
        with self.assertRaises(ValidationError):
            UpdateLinkFieldRequestBody.model_validate({"type": "Link"})

    def test_link_create_and_response_models(self) -> None:
        from uuid import uuid4

        from pydantic import TypeAdapter as _TypeAdapter

        from teamstorm.models.attributes import AttributeFieldValue, LinkFieldValueModel
        from teamstorm.models.workitems_attributes_create import (
            CreateLinkFieldRequestBody,
            CreateWorkitemAttributeRequestBody,
        )

        attr_id = uuid4()
        created = _TypeAdapter(CreateWorkitemAttributeRequestBody).validate_python(
            {"type": "Link", "id": str(attr_id), "value": "https://example.com"}
        )
        self.assertIsInstance(created, CreateLinkFieldRequestBody)
        with self.assertRaises(ValidationError):
            CreateLinkFieldRequestBody(id=attr_id, value="h" * 2049)

        value = _TypeAdapter(AttributeFieldValue).validate_python(
            {"type": "Link", "id": str(attr_id), "name": "Docs", "value": None}
        )
        self.assertIsInstance(value, LinkFieldValueModel)
        self.assertIsNone(value.value)


if __name__ == "__main__":
    unittest.main()
