# WAS traditional公式イメージ
FROM icr.io/appcafe/websphere-traditional:latest

# Antビルド済みのWARファイルを配置
COPY --chown=was:root \
    01-Basic-Project/struts1-sample/dist/struts1-sample.war \
    /work/app/struts1-sample.war

# 自動デプロイスクリプトを配置
COPY --chown=was:root \
    02-WAS-Traditional/docker/scripts/deploy.py \
    /work/config/deploy.py

# WASの設定およびアプリケーションのデプロイ
RUN /work/configure.sh