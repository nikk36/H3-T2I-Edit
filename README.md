# H3-T2I-Edit

A RunPod queue worker for still images. Send a prompt alone, add a source to edit, or add a second image as a visual reference. The worker constructs its own ComfyUI graph. No arbitrary graph input or remote image URLs.

## Deploy

1. Attach a network volume to a temporary Pod at /workspace. Clone this repository and run the following from its root. Use HF_TOKEN on the provisioning Pod if needed. Check the upstream terms before downloading.

       python -m pip install huggingface_hub
       python provision.py --root /workspace

2. Confirm the three files from [models.json](models.json) exist under /workspace/models. Ref2VA is different from the video worker's FL2VA checkpoint. A shared volume can reuse the matching encoder and video VAE.
3. Check [Actions](https://github.com/nikk36/H3-T2I-Edit/actions) for a successful publish. Create a RunPod Serverless queue endpoint with ghcr.io/nikk36/h3-t2i-edit:latest or the published sha- tag. Configure GHCR read credentials if private. Leave the start command blank and attach the same volume at /runpod-volume.
4. Start with one CUDA 13 compatible GPU and a 48 GB VRAM target, ample host RAM for offload, 0 active workers, maximum 1 worker, one job per worker and a 1500-second execution timeout. These are initial estimates. Measure actual memory and latency before scaling. Test a small text request first.
5. Set RUNPOD_ENDPOINT_ID and RUNPOD_API_KEY in your local shell or backend secret store. Keep the key out of browser code. Each live request can incur charges.

## Try it from Windows PowerShell

Run from the repository root with Python 3.10+. The client uses only the standard library. Append --dry-run to check packaging without sending anything. Use a fresh output name for each run.

    python generate.py "An isolated lighthouse on a rocky coast, morning mist" --out coast.png

    python generate.py "Replace the background with an ocean at sunset. Preserve the subject and lighting." --source portrait.jpg --out ocean.png

    python generate.py "Change only the arms to match the reference's muscle definition. Preserve the original pose, face, hands and clothing." --source portrait.jpg --reference arms.jpg --mask arms-mask.png --out edited.png

Crop the reference around the relevant feature. The mask is optional. Use a grayscale PNG aligned to the source after EXIF rotation. White selects the generated result, black keeps the decoded original pixels and gray blends them. Feather edges for a softer transition. This is post-generation compositing. It cannot guarantee anatomy or alignment. Without a mask the model can redraw the entire image.

## Backend contract

POST /v2/ENDPOINT_ID/run with Bearer authentication. Poll /v2/ENDPOINT_ID/status/JOB_ID. A completed response contains output.image (base64 PNG), output.format and output.seed. Decode the Base64 before displaying. Example request body with placeholders:

    {"input":{"prompt":"Match only the sleeves to the reference","source":"BASE64","reference":"BASE64","seed":42}}

Only prompt is required. Omit unused fields. Supply still PNG, JPEG or WebP bytes encoded as base64. The worker adds Picture tags in source-first order. Edits derive canvas size from the source near 1 MP. Masked outputs return to original dimensions. For generation alone width and height default to 1024 and must be multiples of 32 between 256 and 1536, at most 1.2 MP. Compress large images before sending. Treat inputs and outputs as private data and use images you have permission to process.

## Implementation

Based on [cicalooo/ComfyUI-MM-1Frame](https://github.com/cicalooo/ComfyUI-MM-1Frame) at revision 3e1b1f467c74526fc034fa2731c37457dcfc1845. Uses the Balanced native five-frame profile, recommended still selection, INT8 ConvRot VAE, 20 sa_solver/simple steps and BasicGuider. The Docker build installs the upstream extension and pins ComfyUI 0.50.0. See [model terms](https://huggingface.co/Comfy-Org/MiniMax-H3). The repository license covers this project's code. Third-party components retain their own terms.

Edit app/still.api.json for graph defaults and app/still.py for image ordering and prompt behavior. A push to main rebuilds the image. Updating weights requires provisioning the volume. The offline tests cover graph wiring and masking. GPU execution needs a live endpoint.
