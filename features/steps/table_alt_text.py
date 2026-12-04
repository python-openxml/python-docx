"""Steps for table alternative-text properties."""

from io import BytesIO

from behave import then, when
from behave.runner import Context

from docx import Document


@when("I set the table alternative-text {property_name} to {value}")
def when_set_table_alternative_text(context: Context, property_name: str, value: str):
    text = None if value == "None" else "" if value == "empty" else value
    setattr(context.table_, property_name, text)


@when("I save and reload the table alternative-text document")
def when_round_trip_table_alternative_text(context: Context):
    stream = BytesIO()
    context.table_.part.document.save(stream)
    stream.seek(0)
    context.table_ = Document(stream).tables[0]


@then("the table alternative-text {property_name} is {value}")
def then_table_alternative_text(context: Context, property_name: str, value: str):
    expected = None if value == "None" else "" if value == "empty" else value
    assert getattr(context.table_, property_name) == expected
