# 04-Java-Migration

## 1. 概要

03-WAS-Liberty の IBM Java 8 環境から Eclipse Temurin Java 25 LTS（HotSpot）へ移行する検証環境。
WAS Liberty、Java EE 7、Struts 1.3.10 を維持し、Java 8 でビルドした既存 WAR を使用する。Java ソースおよび Ant ビルド設定は変更しない。

## 2. 検証環境

| 項目 | 設定 |
|---|---|
| OS | WSL Ubuntu / Docker |
| WAS Liberty | 26.0.0.11（BASE_ILAN） |
| Java | Eclipse Temurin 25.0.5.1+2-LTS |
| JVM | HotSpot / G1GC |
| Java EE | 7.0 |
| Servlet / JSP | 3.1 / 2.3 |
| Struts | 1.3.10 |
| HTTP / HTTPS | 9083 / 9445 |

## 3. ディレクトリ構成

```text
04-Java-Migration/
├── README.md
└── docker/
    ├── Dockerfile
    ├── compose.yaml
    └── config/
        ├── server.xml
        └── jvm.options
```

## 4. WAR の作成

リポジトリルートから実行する。Java 8 と Ant が利用可能であること。

```bash
cd 01-Basic-Project/struts1-sample
ant
jar -cvf dist/struts1-sample.war -C dist/struts1-sample .
cd ../..
```

build/、dist/ は Git 管理対象外のため、別端末では事前に生成する。

## 5. Docker イメージの取得

```bash
docker pull icr.io/appcafe/websphere-liberty:26.0.0.11-kernel-java25-openj9-ubi-minimal
docker pull eclipse-temurin:25-jdk
```

## 6. Dockerfile

```dockerfile
# Eclipse Temurin Java 25
FROM eclipse-temurin:25-jdk AS temurin

# IBM WebSphere Liberty
FROM icr.io/appcafe/websphere-liberty:26.0.0.11-kernel-java25-openj9-ubi-minimal

# Liberty のサーバー設定
COPY --chown=1001:0 \
    04-Java-Migration/docker/config/server.xml \
    /config/server.xml

# Java EE 機能のインストール
RUN features.sh

# 既存 WAR の配置
COPY --chown=1001:0 \
    01-Basic-Project/struts1-sample/dist/struts1-sample.war \
    /config/apps/struts1-sample.war

# IBM Semeru で構成処理を実行
RUN configure.sh

# Temurin の配置
COPY --from=temurin /opt/java/openjdk /opt/java/temurin

# 実行時 Java の切り替え
ENV JAVA_HOME=/opt/java/temurin
ENV PATH="${JAVA_HOME}/bin:${PATH}"

# OpenJ9 固有のオプションを無効化
ENV JAVA_TOOL_OPTIONS=""

# JVM の実行時設定
COPY --chown=1001:0 \
    04-Java-Migration/docker/config/jvm.options \
    /config/jvm.options
```

構成処理は IBM Semeru、アプリケーション実行は Temurin を使用する。両方の Java がイメージ内に残る。

## 7. compose.yaml

```yaml
name: was-liberty-java25
services:
  was-liberty-java25:
    image: struts1-was-liberty-java25-temurin:local
    build:
      context: ../..
      dockerfile: 04-Java-Migration/docker/Dockerfile
    container_name: was-liberty-java25
    hostname: was-liberty-java25
    ports:
      - "127.0.0.1:9083:9080"
      - "127.0.0.1:9445:9443"
```

## 8. server.xml

```xml
<?xml version="1.0" encoding="UTF-8"?>
<server description="Struts1 WAS Liberty Java25 Temurin">
    <featureManager>
        <feature>javaee-7.0</feature>
    </featureManager>
    <httpEndpoint id="defaultHttpEndpoint" host="*"
                  httpPort="9080" httpsPort="9443" />
    <webApplication id="struts1-sample" name="struts1-sample"
                    location="struts1-sample.war"
                    contextRoot="/struts1-sample" />
</server>
```

## 9. jvm.options

```text
# 初期ヒープサイズ
-Xms64m

# 最大ヒープサイズ
-Xmx256m
```

小規模サンプル向けの検証値。本番向けの推奨値ではない。CPU 数や GC 方式は変更しない。

## 10. 起動・停止

リポジトリルートから実行する。

```bash
cd 04-Java-Migration/docker
docker compose up --build -d
docker compose logs -f
```

ログ表示の終了は Ctrl+C（コンテナは停止しない）。

```bash
# 停止
docker compose stop
# 再開
docker compose start
# コンテナ・ネットワークの削除
docker compose down
```

## 11. 動作確認

- HTTP: http://localhost:9083/struts1-sample/
- HTTP Action: http://localhost:9083/struts1-sample/hello.do
- HTTPS: https://localhost:9445/struts1-sample/
- HTTPS Action: https://localhost:9445/struts1-sample/hello.do

HTTPS は開発用証明書の警告が表示される場合がある。

```bash
docker exec was-liberty-java25 /opt/ibm/wlp/bin/productInfo version
docker exec was-liberty-java25 java -version
docker exec was-liberty-java25 printenv JAVA_HOME
```

確認済みの結果：

```text
Product name: WebSphere Application Server
Product version: 26.0.0.11
Product edition: BASE_ILAN
openjdk version "25.0.5.1" 2026-11-17 LTS
OpenJDK Runtime Environment Temurin-25.0.5.1+2
OpenJDK 64-Bit Server VM Temurin-25.0.5.1+2
JAVA_HOME: /opt/java/temurin
```

起動ログでアプリケーション起動（1.132 秒）、サーバー起動（4.266 秒）を確認済み。これらはヒープ調整前の計測値。ブラウザでの業務動作確認結果は未記録。

## 12. リソース比較

```bash
docker stats --no-stream was-traditional was-liberty-java8 was-liberty-java25
docker images
```

ヒープ調整前の実測値：

| 項目 | 02-Traditional | 03-Liberty | 04-Java-Migration |
|---|---:|---:|---:|
| Java | IBM 8 | IBM 8 | Temurin 25 |
| DISK USAGE | 3.61GB | 1.13GB | 1.29GB |
| CONTENT SIZE | 1.50GB | 392MB | 386MB |
| メモリ | 324MiB | 218.1MiB | 582.4MiB |
| CPU | 1.63% | 1.22% | 2.43% |
| PIDS | 159 | 161 | 182 |

Traditional 比で Java 25 環境のイメージ容量は約64.3%削減。Liberty Java 8 比でメモリ使用量は約2.67倍。単発計測であり、負荷試験ではない。JVM、ベース OS、共有クラスキャッシュなどの条件も異なる。

## 13. JVM 設定確認

```bash
docker exec was-liberty-java25 jcmd -l
docker exec was-liberty-java25 jcmd 1 VM.flags
docker exec was-liberty-java25 jcmd 1 GC.heap_info
```

| 項目 | 調整前 | 調整後 |
|---|---:|---:|
| 初期ヒープ | 248MiB | 64MiB |
| 最大ヒープ | 約3962MiB | 256MiB |
| G1 リージョン | 2MiB | 1MiB |
| JIT コンパイラスレッド | 15 | 15 |
| 並行 GC スレッド | 6 | 6 |
| GC | G1GC | G1GC |

調整前の実ヒープは committed 160MiB、used 約70.3MiB。調整後は VM.flags で設定反映を確認済み。コンテナ全体のメモリ再計測は未実施。最大ヒープは物理メモリ使用量とは異なる。

## 14. トラブルシューティング

### configure.sh の失敗

Temurin に切り替えた後で configure.sh を実行すると、Java の Usage 表示および awk のエラーが発生した。OpenJ9 固有の共有クラスキャッシュ処理との非互換が原因と考えられる。

対策：configure.sh を IBM Semeru で実行した後に Temurin を配置し、JAVA_HOME、PATH、JAVA_TOOL_OPTIONS を変更する。この構成で起動成功を確認済み。

### CWWKS9660E

Java EE 7 の ORB 機能がユーザーレジストリーを要求する。ORB ベースのコンポーネントを使用しない今回のサンプルでは、ログの説明に従い無視できる。EJB などを利用する場合は適切な設定が必要。

### jvm.options が見つからない

Docker ビルド時に COPY が失敗する場合は docker/config/jvm.options の存在、ファイル名、.dockerignore を確認する。

## 15. 検証結果と残課題

- WAS Liberty と Java EE 7 を維持した Java 25 / HotSpot での起動に成功。
- Java 8 でビルドした既存 WAR を使用。Java 25 による再コンパイルは未実施。
- ヒープ設定の反映を確認済み。調整後のリソース計測は未実施。
- ブラウザ動作、負荷試験、業務機能全体の互換性は別途確認する。
- IBM 公式イメージを改変した検証構成であり、Temurin との組み合わせの正式サポート可否は未確認。
- Struts 1 は保守終了済み。本検証は移行互換性の確認であり、本番運用の安全性を保証するものではない。
- WAS Liberty のライセンスは起動ログに示される開発・限定本番利用条件に従う。
