# Eclipse Temurin Java 25
FROM eclipse-temurin:25-jdk AS temurin

# IBM WebSphere Liberty
FROM icr.io/appcafe/websphere-liberty:26.0.0.11-kernel-java25-openj9-ubi-minimal

# Libertyのサーバー設定
COPY --chown=1001:0 \
    04-Java-Migration/docker/config/server.xml \
    /config/server.xml

# Java EE機能のインストール
RUN features.sh

# 既存のWARファイルを配置
COPY --chown=1001:0 \
    01-Basic-Project/struts1-sample/dist/struts1-sample.war \
    /config/apps/struts1-sample.war

# IBM Semeruを使用してLibertyの構成処理を実行
RUN configure.sh

# Eclipse Temurin Java 25を配置
COPY --from=temurin \
    /opt/java/openjdk \
    /opt/java/temurin

# Java実行環境をTemurinに変更
ENV JAVA_HOME=/opt/java/temurin
ENV PATH="${JAVA_HOME}/bin:${PATH}"

# OpenJ9固有のJVMオプションを無効化
ENV JAVA_TOOL_OPTIONS=""

# JVMの実行時設定を配置
COPY --chown=1001:0 \
    04-Java-Migration/docker/config/jvm.options \
    /config/jvm.options