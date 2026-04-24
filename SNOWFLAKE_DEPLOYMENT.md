# Snowflake Deployment

This app should be deployed to Streamlit in Snowflake container runtime.

Why container runtime:

- The app uses native computer vision packages such as `opencv-python-headless` and `onnxruntime`.
- The app expects a local YOLO ONNX model file.
- Warehouse runtime is usually too restrictive for this dependency set.

## What changed

- Cortex chat now uses the active Snowpark session inside Snowflake.
- The app now looks for a bundled model file at `models/yolo26n.onnx`.
- In Snowflake, the app no longer tries to download the model from Hugging Face at runtime.
- If `SNOWFLAKE_STAGE` is configured, uploaded videos are also copied to that internal stage.

## Before deploy

1. Put your YOLO ONNX model at `models/yolo26n.onnx`.
2. Update placeholders in `snowflake.yml`:
   - `YOUR_QUERY_WAREHOUSE`
   - `YOUR_COMPUTE_POOL`
3. If your Snowflake account does not allow package downloads from PyPI by default, create an external access integration for the container runtime or provide wheel files locally.
4. Grant your role access to the target database, schema, warehouse, compute pool, and Cortex model usage.

## Recommended deploy path

Using Snowflake CLI:

```bash
snow streamlit deploy --replace
```

Using SQL:

1. Replace `YOUR_QUERY_WAREHOUSE` and `YOUR_COMPUTE_POOL` in `deploy_snowflake.sql`.
2. Run the script from a machine that can access Snowflake.

## Optional settings

Set these as environment variables or secrets in Snowflake if needed:

- `CORTEX_MODEL`
- `YOLO_MODEL`
- `SNOWFLAKE_STAGE`
- `SNOWFLAKE_VIDEO_STAGE_PATH`
- `FRAME_SKIP`
- `CONF_THRESHOLD`
- `IOU_THRESHOLD`

## Notes

- `app.yaml` is for the earlier FastAPI deployment path and is not used for Streamlit in Snowflake.
- The app still performs video analysis inside the app runtime, so compute sizing matters.
- The bundled model file is required for Snowflake deployment.
