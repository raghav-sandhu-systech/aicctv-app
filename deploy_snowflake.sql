CREATE OR REPLACE STAGE corevision_streamlit_stage;

PUT file://streamlit_app.py @corevision_streamlit_stage overwrite=true auto_compress=false;
PUT file://requirements.txt @corevision_streamlit_stage overwrite=true auto_compress=false;
PUT file://.streamlit/config.toml @corevision_streamlit_stage/.streamlit/ overwrite=true auto_compress=false;
PUT file://app/agent.py @corevision_streamlit_stage/app/ overwrite=true auto_compress=false;
PUT file://app/ask_video.py @corevision_streamlit_stage/app/ overwrite=true auto_compress=false;
PUT file://app/engine.py @corevision_streamlit_stage/app/ overwrite=true auto_compress=false;
PUT file://app/main.py @corevision_streamlit_stage/app/ overwrite=true auto_compress=false;
PUT file://app/models.py @corevision_streamlit_stage/app/ overwrite=true auto_compress=false;
PUT file://app/settings.py @corevision_streamlit_stage/app/ overwrite=true auto_compress=false;
PUT file://app/storage.py @corevision_streamlit_stage/app/ overwrite=true auto_compress=false;
PUT file://app/__init__.py @corevision_streamlit_stage/app/ overwrite=true auto_compress=false;
PUT file://models/yolo26n.onnx @corevision_streamlit_stage/models/ overwrite=true auto_compress=false;

CREATE OR REPLACE STREAMLIT corevision_analytics
  FROM '@corevision_streamlit_stage'
  MAIN_FILE = 'streamlit_app.py'
  QUERY_WAREHOUSE = YOUR_QUERY_WAREHOUSE
  RUNTIME_NAME = 'SYSTEM$ST_CONTAINER_RUNTIME_PY3_11'
  COMPUTE_POOL = YOUR_COMPUTE_POOL;

ALTER STREAMLIT corevision_analytics ADD LIVE VERSION FROM LAST;
