# AI redraw with GPT Image 2 (Codex only)

Use this only after the plain-code result is done and shown, and only when the member says yes to an AI redraw. Checked against OpenAI's documentation on 2026-12-09; sources at the end.

## Before the first image-tool call

Sending the member's image to OpenAI cannot be undone, and it spends their usage, so treat it as an irreversible action. Even when the member asked for the redraw or extend themselves, tell them this in plain words and get a yes in this conversation before you call the image tool:

- It runs on Codex's built-in image tool, which uses GPT Image 2 and counts toward their Codex usage. OpenAI says image turns use the included limits "3-5x faster on average", and the tool isn't available on the Free plan.
- It is a redraw, not a copy. Faces, text and small details can change. OpenAI's own advice is to check "text, layout, identity, and details that should survive an edit."
- The image is sent to OpenAI.
- The plain-code version stays. They'll see both side by side and pick.

## The prompt shape: LOCK, CHANGE, VERIFY

Fill it from your audit notes. Name every face, every piece of text (exact words in quotes, same capitals) and the layout under LOCK. Ask for one kind of change per pass.

```text
Edit the attached image. Change only image quality.

LOCK (do not change in any way):
- the face, facial features, skin tone, expression, hairstyle, pose and identity of [who/where]
- the text "[EXACT TEXT]" with the same spelling, capitals, font look and position
- the layout, proportions, perspective, camera angle, framing, colours and lighting
- every object; do not add or remove anything

CHANGE:
- [clean up the JPEG blocking / reduce the noise / sharpen fine detail in hair and fabric]

VERIFY before returning the image:
- every locked element is unchanged; the person is not reinterpreted as someone else
- the text reads exactly "[EXACT TEXT]"
- no objects, text, logos or watermarks were added
Make no other improvements. If the change conflicts with something locked, say so instead of editing.
```

**Fix one flaw** (one pass each, feed the result into the next pass and repeat the LOCK list):

```text
Remove [the halo around the hair / the smear on the left sleeve]. Change only that.
Keep the face, identity, the text "[EXACT TEXT]", colours and composition unchanged. Do not change anything else.
```

If a pass damages something locked, drop that result. Attach the last good version and run the pass again from it; never build on the rejected one. If it fails twice the same way, stop and keep the plain-code version for that detail.

**Extend to a new shape** (Print-ready, when the member picked AI extend):

```text
Extend this image to a [2:3 portrait] frame. Keep the original image, subject, face, identity and the text "[EXACT TEXT]"
unchanged and in the same place. Add only new [background / scenery] at the [top and bottom] that continues the existing
lighting, perspective and style. Do not add new subjects, text, logos or watermarks.
```

OpenAI documents no dedicated outpainting method for GPT Image 2 (only "transform or extend an existing asset"), so treat extend results as a draft and always run `composite` afterwards (below).

## Sizes

- Width and height must be multiples of 16, aspect between 1:3 and 3:1.
- Above 2560x1440 is experimental and 3840x2160 is the maximum. So for a 4K portrait (2731x4096) ask for the largest size that fits the shape, then finish the last step to the target size with the plain-code `enhance` on the AI result.
- `input_fidelity` is not supported on gpt-image-2: leave it out.

## Steps in Codex

1. Ask the built-in image tool (you can write `$imagegen` in the request) to edit the original, with the prompt above. Attach the original as the only image.
2. Find the saved file. OpenAI does not document where Codex saves generated images, so look for the newest image file the tool reports, or search the Codex home folder for it. Do not trust "done" without the file.
3. Copy it into the `image-prep/` folder as `NAME_ai_LABEL.png`. Finish the size with `image_prep.py enhance` if needed, then `image_prep.py convert --to png` on it to drop any metadata.
4. For extend only: `image_prep.py composite ORIGINAL AI_RESULT` puts the original pixels back in the middle, so only the new edges come from the AI.
5. Run `verify.py` on the AI version too.
6. `image_prep.py compare CODE_VERSION AI_VERSION --focus FACE_X,FACE_Y --focus TEXT_X,TEXT_Y --labels "plain code" "AI redraw"` and show both sheets. Check two things separately: the asked-for change happened, and nothing else moved. Read every piece of text letter by letter against the audit, and look at faces, hands and edges for changes or added objects. Tell the member what you see. The member picks; keep both files.

## Model status

OpenAI lists `gpt-image-2` as deprecated in the API (notice 2026-11-10, shutdown 2027-02-10, replacements `gpt-image-2.6-sunburst` or `gpt-image-2.6-flare`). Codex's own docs still name gpt-image-2 for its built-in tool. The prompt shape above is the same for the newer models.

## Sources (read 2026-12-09)

- Codex image generation: https://learn.chatgpt.com/docs/image-generation
- Codex pricing (usage limits, Free plan): https://learn.chatgpt.com/codex/pricing
- Image prompting guide: https://developers.openai.com/cookbook/examples/multimodal/image-gen-models-prompting-guide
- Image edit API reference: https://developers.openai.com/api/reference/resources/images/methods/edit/
- Image generation guide: https://developers.openai.com/api/docs/guides/image-generation
- Deprecations: https://developers.openai.com/api/docs/deprecations
- The LOCK / CHANGE / VERIFY layout, the start-again-from-the-last-good-version step and the two-part check follow the author's own GPT Image 2 production and workshop notes.
