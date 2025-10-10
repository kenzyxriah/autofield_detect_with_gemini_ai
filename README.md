# Automated Form Field Detection with Gemini Vision-Language Model


Modern e-signature systems can use multimodal LLMs to directly spot where fillable fields go on a document image. I propose a pipeline using a single vision-enabled foundation model (like Google’s Gemini) to identify all candidate fields and label them, avoiding separate OCR/text pipelines. In practice the pipeline would be: convert each PDF page to an image, send the image plus a prompt (e.g. “Detect fields for Name, Date, Signature”) to the model API, and parse its JSON output. The model would return a list of fields, each with a normalized bounding box [y_min,x_min,y_max,x_max] and a predicted type (Text, Date, Signature, etc.). For instance, you could configure the Gemini API’s response_schema to an array of objects with properties type (enum Text/Date/Signature) and box_2d. The model then outputs precisely that JSON. To use it, one would upload the image via the GenAI Files API and call generate_content with a prompt describing the task. The returned coordinates (normalized 0–1000) must be scaled back to pixel units (divide by 1000 and multiply by image width/height). This approach eliminates manual OCR steps; the model “instantly finds fields” by vision-language reasoning.

Step 1: Convert each PDF page to an image.
Step 2: Call the vision-capable model (e.g. Gemini) with the image and an instruction like “Identify all fillable fields for name, date, signature in this form. For each, output JSON with keys type and box_2d.” Use the API’s structured output (JSON schema) so it returns a clear list of objects.
Step 3: Receive JSON of the form [{"type":"Text","box_2d":[y0,x0,y1,x1]}, …].
Step 4: Convert box_2d from normalized to actual pixels using the width/height.
Step 5: Map each type to the form control (Text, Date, Signature). Review/adjust results as needed 

**Using Google Gemini API for Field Detection**

Google’s Gemini is well-suited for this. Gemini can process image inputs and “provide bounding box coordinates for objects in images” on demand

You can enforce structured output by using Gemini’s response_schema. For instance, define a JSON schema with an array of objects each having fields type (enum of Text, Date, Signature) and box_2d (array of four ints). Then the API will constrain the response to valid JSON. In practice, the code (Python SDK) might look like:

```
resp = client.models.generate_content(
    model="gemini-2.0-flash",
    contents=[image_part, text_prompt_part],
    config={
      "responseMimeType":"application/json",
      "responseSchema":[
        {"type":"object","properties":{
            "type":{"type":"string","enum":["Text","Date","Signature"]},
            "box_2d":{"type":"array","items":{"type":"integer"},"minItems":4,"maxItems":4}
        }}
      ]
    }
)

```

This yields a JSON array of objects. Empirically, Gemini bounding boxes are reasonably accurate for broad objects (as seen with goats simonwillison.net) but have some limitations on precise form layouts. In one forum test, users noted Gemini “tends to be bad at getting a specific bounding box for a term in a form/document”. It can detect many fields at once, but may misalign finer details if not prompted well. To improve results, use the latest Gemini version (e.g. 2.5 Pro) and refine the prompt (e.g. explicitly naming expected field labels). Always review and correct the AI’s suggestions – consider the AI’s output as candidate fields to confirm or adjust.
