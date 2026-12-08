"""Deploy AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF on SageMaker with llama.cpp.

Requirements (not part of agent-reach's own dependencies). Needs SageMaker
Python SDK v3 (v2 lacks the sagemaker.core / ModelServer.LLAMACPP APIs);
use a separate virtualenv and -U so an existing v2 install gets upgraded:
    python -m venv .venv-sagemaker && . .venv-sagemaker/bin/activate
    pip install -U "sagemaker>=3,<4" boto3

Usage:
    python scripts/deploy_qwen_sagemaker.py            # deploy, test, then delete endpoint
    KEEP_ENDPOINT=1 python scripts/deploy_qwen_sagemaker.py   # keep it running

Environment variables:
    SAGEMAKER_ROLE_ARN  IAM role for SageMaker (falls back to execution role,
                        then to the IAM role named "sagemaker_execution_role").
    INSTANCE_TYPE       Default ml.g6e.xlarge (1x L40S, 48 GB). The Q4_K_M weights
                        are ~38.6 GB (two shards: 24.5 + 14.1 GB), leaving ~9 GB
                        for KV cache and buffers at the 16k context below. Do not
                        use a single 24 GB GPU (e.g. ml.g6.2xlarge); for more
                        headroom use ml.g6e.12xlarge or the IQ4_XS quant (~35 GB).
    KEEP_ENDPOINT       Set to 1 to skip deleting the endpoint at the end.
"""

import json
import os

import boto3
from sagemaker.core.helper.session_helper import Session, get_execution_role
from sagemaker.serve import ModelBuilder, ModelServer
from sagemaker.serve.builder.schema_builder import SchemaBuilder

MODEL_ID = "AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF"
# Split GGUF: llama.cpp loads the remaining shards automatically when they are
# downloaded next to the first one. If the container fails with a missing-split
# error, choose a single-file quant from the repo instead.
GGUF_FILE = "Qwen4-35B-A3B-Uncensored-AD-Q4_K_M-00001-of-00002.gguf"
INSTANCE_TYPE = os.environ.get("INSTANCE_TYPE", "ml.g6e.xlarge")
KEEP_ENDPOINT = os.environ.get("KEEP_ENDPOINT") == "1"


def resolve_role() -> str:
    role = os.environ.get("SAGEMAKER_ROLE_ARN")
    if role:
        return role
    try:
        return get_execution_role()
    except ValueError:
        iam = boto3.client("iam")
        return iam.get_role(RoleName="sagemaker_execution_role")["Role"]["Arn"]


# Every llama-server flag can be set as LLAMA_ARG_<FLAG>, e.g. --ctx-size -> LLAMA_ARG_CTX_SIZE.
env = {
    "LLAMA_ARG_HF_REPO": MODEL_ID,
    "LLAMA_ARG_HF_FILE": GGUF_FILE,
    "LLAMA_ARG_N_GPU_LAYERS": "999",  # offload all layers to GPU
    "LLAMA_ARG_CTX_SIZE": "16384",  # total context, shared across parallel slots
    "LLAMA_ARG_N_PARALLEL": "4",  # concurrent requests
    "LLAMA_ARG_FLASH_ATTN": "on",
    # For image input, also set LLAMA_ARG_MMPROJ to the repo's mmproj-*.gguf file.
}

request = {
    "messages": [{"role": "user", "content": "What is deep learning?"}],
    "max_tokens": 256,
}

schema_builder = SchemaBuilder(
    sample_input=request,
    sample_output={"choices": [{"message": {"role": "assistant", "content": "Generated response."}}]},
)


def main() -> None:
    model_builder = ModelBuilder(
        model=MODEL_ID,
        model_server=ModelServer.LLAMACPP,
        env_vars=env,
        role_arn=resolve_role(),
        sagemaker_session=Session(),
        instance_type=INSTANCE_TYPE,
        schema_builder=schema_builder,
    )
    model_builder.build()

    # First start downloads ~38.6 GB of weights, hence the long timeout.
    try:
        predictor = model_builder.deploy(
            initial_instance_count=1,
            instance_type=INSTANCE_TYPE,
            container_timeout_in_seconds=1800,
        )
    except BaseException:
        # The endpoint may already exist and be billing even though deploy() failed.
        print(
            "deploy() failed: check SageMaker > Inference > Endpoints in the console "
            "and delete any endpoint this run created."
        )
        raise

    try:
        res = predictor.invoke(
            body=json.dumps(request),
            content_type="application/json",
            custom_attributes="route=/v1/chat/completions",
        )
        out = json.loads(res.body.read())
        print(out["choices"][0]["message"]["content"])
    finally:
        if KEEP_ENDPOINT:
            print("Endpoint left running - delete it when done to stop billing.")
        else:
            predictor.delete_endpoint()
            print("Endpoint deleted.")


if __name__ == "__main__":
    main()
