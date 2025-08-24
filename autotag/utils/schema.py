from google.genai import types

def build_response_schema():
    return types.Schema(
        type="array",  
        items=types.Schema(
            type="object",
            properties={
                "type": types.Schema(
                    type="string",
                    enum=["Text", "Date", "Signature", "Checkbox"] # our a fixed outcome
                ),
                "box_2d": types.Schema(
                    type="array",
                    items=types.Schema(type="integer"),
                    min_items=4,
                    max_items=4
                )
            },
            required=["type", "box_2d"]
        ),
    )