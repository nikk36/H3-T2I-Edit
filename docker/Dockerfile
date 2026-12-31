# Model-specific RunPod ComfyUI worker.
# Set RUNPOD_COMFYUI_TAG to a currently supported, tested worker-comfyui base tag.
ARG RUNPOD_COMFYUI_TAG=5.1.0-base
FROM runpod/worker-comfyui:${RUNPOD_COMFYUI_TAG}


# Keep model weights on the RunPod Network Volume, not in this image.
# Keep the RunPod entrypoint and volume mapping, replace the bundled ComfyUI.
WORKDIR /
RUN git clone --depth 1 --branch v0.50.0 https://github.com/Comfy-Org/ComfyUI.git /tmp/comfy-release \
 && test "$(git -C /tmp/comfy-release rev-parse HEAD)" = 908b255d84823bcd8449ce149bdd1ef3706a6490 \
 && cp /comfyui/extra_model_paths.yaml /tmp/comfy-release/ \
 && rm -rf /tmp/comfy-release/.git /comfyui \
 && mv /tmp/comfy-release /comfyui
RUN /opt/venv/bin/python -m pip install --no-cache-dir --upgrade torch==2.10.0 torchvision==0.25.0 torchaudio==2.10.0 --index-url https://download.pytorch.org/whl/cu130 \
 && /opt/venv/bin/python -m pip install --no-cache-dir -r /comfyui/requirements.txt huggingface_hub requests \
 && cd /comfyui \
 && python -c "import comfyui_version as v, torch, runpod; print('ComfyUI', v.__version__); assert v.__version__ == '0.50.0' and torch.version.cuda == '13.0'" \
 && python main.py --help > /dev/null
LABEL org.opencontainers.image.version="0.50.0"


RUN git clone https://github.com/cicalooo/ComfyUI-MM-1Frame.git /comfyui/custom_nodes/ComfyUI-MM-1Frame \
 && cd /comfyui/custom_nodes/ComfyUI-MM-1Frame && git checkout --detach 3e1b1f467c74526fc034fa2731c37457dcfc1845 && rm -rf .git
WORKDIR /app
COPY app/ /app/
COPY models.json /app/
COPY paths.yaml /comfyui/extra_model_paths.yaml
COPY tests.py /app/
RUN python tests.py && python -c "import runpod, PIL, huggingface_hub"
CMD ["python", "-u", "/app/worker.py"]
