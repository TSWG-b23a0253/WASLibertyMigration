# IBM WebSphere Liberty + IBM Java 8
FROM icr.io/appcafe/websphere-liberty:kernel-java8-ibmjava-ubi

# Libertyのサーバー設定を配置
COPY --chown=1001:0 \
    03-WAS-Liberty/docker/config/server.xml \
    /config/server.xml

# server.xmlに定義した機能をインストール
RUN features.sh

# Antビルド済みのWARファイルを配置
COPY --chown=1001:0 \
    01-Basic-Project/struts1-sample/dist/struts1-sample.war \
    /config/apps/struts1-sample.war

# Libertyの構成を適用
RUN configure.sh