# 02-WAS-Traditional

## 1. 目的

既存の Struts1 アプリケーションを Java 8 のまま IBM WebSphere Application Server traditional（以下 WAS）へ移行し、WAS Liberty への移行前の基準環境を構築する。01-Basic-Project の Java ソースおよび Ant 定義は変更しない。

## 2. 検証環境・結果

検証日：2026年12月24日 UTC（日本時間12月25日）。

| 項目             | 内容                                         |
|------------------|----------------------------------------------|
| ホスト           | Windows / WSL Ubuntu                         |
| 実行環境         | Docker / Docker Compose                      |
| WAS              | 9.0.5.29（BASE、x86-64）                     |
| IBM SDK          | 8.0.8.76（SR8 FP76）                         |
| Java             | 1.8.0_513                                    |
| JVM              | IBM J9 VM 2.9                                |
| Servlet          | 3.1（HTTPレスポンスで確認）                  |
| アプリケーション | Struts1 Sample                               |
| ビルド           | Ant、jar コマンドによる WAR 化               |
| デプロイ         | Docker イメージ構築時の wsadmin 自動デプロイ |

## 3. Installation Manager の検討経緯

当初は WSL に WAS を直接インストールする予定だった。IBM Installation Manager 1.10.1.4 の Linux x86_64 向け Install Kit（`1.10.1.4-IBMIM-LINUX-X86_64-20260506_0701`）を Fix Central で確認した。

- [IBM Fix Central（Installation Manager）](https://www.ibm.com/support/fixcentral/options?selectionBean.selectedTab=find&selection=ibm%2fRational%3bibm%2fRational%2fIBM+Installation+Manager)
- [1.10.1.4 の検索画面](https://www.ibm.com/support/fixcentral/swg/quickorder?parent=ibm%7ERational&product=ibm/Rational/IBM+Installation+Manager&release=1.10.1.4&platform=Linux&function=all&useReleaseAsTarget=true)

ダウンロード時のライセンス・サポート資格に関する条件を確認し、直接インストールは実施せず Docker 方式へ変更した。Docker 方式でも IBM の利用条件の確認は必要であり、公開イメージであることのみを根拠に無償利用可能とは判断しない。

## 4. ディレクトリ構成

``` text
WASLibertyMigration/
├── 01-Basic-Project/
│   └── struts1-sample/
│       ├── build.xml
│       ├── build.properties
│       └── dist/
│           ├── client.jar
│           ├── struts1-sample/
│           └── struts1-sample.war
└── 02-WAS-Traditional/
    ├── README.md
    └── docker/
        ├── compose.yaml
        ├── Dockerfile
        └── scripts/
            └── deploy.py
```

## 5. 事前準備・WAR生成

WSL 上で Docker、Docker Compose、Ant、Java 8 が利用可能であることを前提とする。

``` bash
docker --version
docker compose version
cd ~/workspace/WASLibertyMigration/01-Basic-Project/struts1-sample
ant
jar -cvf dist/struts1-sample.war -C dist/struts1-sample .
ls -lh dist/
```

Ant の既存成果物を WAR にまとめる。Ant の clean により WAR が消える場合は再生成する。

``` bash
cd ~/workspace/WASLibertyMigration/02-WAS-Traditional
mkdir -p docker/scripts
```

## 6. Docker イメージ

検証時の `docker images` には `ibmcom/websphere-traditional:latest` が存在した。以前提示した Dockerfile では `icr.io/appcafe/websphere-traditional:latest` を指定していたが、実際の Dockerfile の内容は未確認である。本書では検証端末で存在が確認された前者を再現用の既定値とする。新規取得時は配布状況と利用条件を確認すること。

``` bash
docker pull ibmcom/websphere-traditional:latest
```

取得済みの場合は再取得不要。`latest` は将来変化するため、厳密な再現にはタグまたはダイジェストを固定する。

## 7. compose.yaml

配置先：`02-WAS-Traditional/docker/compose.yaml`

``` yaml
services:
  was-traditional:
    image: struts1-was-traditional:local
    build:
      context: ../..
      dockerfile: 02-WAS-Traditional/docker/Dockerfile
    container_name: was-traditional
    hostname: was-traditional
    ports:
      - "127.0.0.1:9043:9043"
      - "127.0.0.1:9080:9080"
      - "127.0.0.1:9443:9443"
    environment:
      ENABLE_BASIC_LOGGING: "true"
```

ビルドコンテキストをリポジトリ直下に設定し、01 の成果物を参照する。ポートはローカル検証向けに限定する。

## 8. Dockerfile

配置先：`02-WAS-Traditional/docker/Dockerfile`

``` dockerfile
FROM ibmcom/websphere-traditional:latest

COPY --chown=was:root \
    01-Basic-Project/struts1-sample/dist/struts1-sample.war \
    /work/app/struts1-sample.war

COPY --chown=was:root \
    02-WAS-Traditional/docker/scripts/deploy.py \
    /work/config/deploy.py

RUN /work/configure.sh
```

公式イメージの configure.sh を利用する構成。`.dockerignore` で WAR が除外されていないことを確認する。

## 9. deploy.py

配置先：`02-WAS-Traditional/docker/scripts/deploy.py`

``` python
# -*- coding: utf-8 -*-

APP_NAME = "struts1-sample"
WAR_PATH = "/work/app/struts1-sample.war"
CONTEXT_ROOT = "/struts1-sample"

options = [
    "-appname", APP_NAME,
    "-contextroot", CONTEXT_ROOT,
    "-usedefaultbindings"
]

print("Installing application: " + APP_NAME)
AdminApp.install(WAR_PATH, options)
AdminConfig.save()
print("Application deployment completed: " + APP_NAME)
```

wsadmin の Jython スクリプトで WAR を登録し、WAS の構成を保存する。イメージ構築時にデプロイするため、コンテナ起動時に手動登録する必要はない。

## 10. ビルド・起動・停止

``` bash
cd ~/workspace/WASLibertyMigration/02-WAS-Traditional/docker
docker compose up --build -d
docker compose ps
docker compose logs -f
```

起動完了の目安は `WSVR0001I: Server server1 open for e-business`。ログ追跡は Ctrl+C で終了できる。

| 操作                 | コマンド                       |
|----------------------|--------------------------------|
| 停止                 | `docker compose stop`          |
| 停止済みコンテナ起動 | `docker compose start`         |
| 再起動               | `docker compose restart`       |
| コンテナ削除         | `docker compose down`          |
| WAR更新後の再構築    | `docker compose up --build -d` |

WAR 更新時は手順5を再実施する。

## 11. アクセス先

| 用途                | URL                                            |
|---------------------|------------------------------------------------|
| 管理コンソール      | https://localhost:9043/ibm/console             |
| トップ画面（HTTPS） | https://localhost:9443/struts1-sample/         |
| Hello画面（HTTPS）  | https://localhost:9443/struts1-sample/hello.do |
| トップ画面（HTTP）  | http://localhost:9080/struts1-sample/          |

管理ユーザーは `wsadmin`。初期パスワード確認コマンド（実際の取得結果は未記録）：

``` bash
docker exec was-traditional cat /tmp/PASSWORD
```

パスワードを Git や README に記載しない。HTTPS ではブラウザに証明書の警告が表示された。ローカル検証用証明書の信頼設定は未実施。

## 12. バージョン確認

``` bash
docker exec was-traditional \
    /opt/IBM/WebSphere/AppServer/bin/versionInfo.sh

docker exec was-traditional \
    /opt/IBM/WebSphere/AppServer/java/8.0/jre/bin/java -version
```

確認結果：

``` text
IBM WebSphere Application Server 9.0.5.29
IBM SDK, Java Technology Edition, Version 8: 8.0.8.76
java version "1.8.0_513"
IBM J9 VM (build 2.9)
```

`java -version` は PATH 未登録のため失敗した。また `AppServer/java/bin/java` は存在しなかった。実際の配置先は次のコマンドで確認した。

``` bash
docker exec was-traditional find /opt/IBM -name java -type f 2>/dev/null
```

## 13. 動作検証結果

| 検証項目          | 結果                     |
|-------------------|--------------------------|
| WAS 起動          | 成功                     |
| WAR デプロイ      | 成功                     |
| HTTPS トップ画面  | 成功（Struts1 Sample）   |
| HTTPS Hello画面   | 成功（Hello Struts 1!）  |
| HTTP curl         | 成功（200 OK、HTML返却） |
| HTTP ブラウザ表示 | 未解決（白画面）         |

HTTP 確認コマンド：

``` bash
curl -i http://localhost:9080/struts1-sample/
```

確認されたレスポンス：`HTTP/1.1 200 OK`、`X-Powered-By: Servlet/3.1`、`Content-Type: text/html; charset=UTF-8`。HTMLには Struts1 Sample の見出しと hello.do へのリンクが含まれていた。

HTTP のブラウザ表示のみ未解決。HTTPS は正常であるため WAS 上での主要な動作検証は成功とする。HTTP の原因は断定せず、Windows PowerShell の `curl.exe`、ブラウザの Network タブ、127.0.0.1 での接続などで切り分ける。

## 14. イメージ容量（検証時）

| イメージ                            | DISK USAGE | CONTENT SIZE |
|-------------------------------------|-----------:|-------------:|
| ibmcom/websphere-traditional:latest |    3.44 GB |      1.44 GB |
| struts1-was-traditional:local       |    3.61 GB |      1.50 GB |
| b23a0253/struts1-liberty-java25:1.0 |    3.61 GB |      1.48 GB |

共有レイヤーがあるため実ディスク消費量は単純合計とは異なる。

## 15. 次工程

| 工程               | 内容                     | 状況         |
|--------------------|--------------------------|--------------|
| 01-Basic-Project   | Java 8 / Tomcat 9        | 完了         |
| 02-WAS-Traditional | Java 8 / WAS traditional | 主要検証完了 |
| 03-WAS-Liberty     | Java 8 / WAS Liberty     | 予定         |
| 04-Java-Migration  | Java 25 / WAS Liberty    | 予定         |

サーバー移行と Java 更新を分離して原因の切り分けを容易にする。

## 16. 本書の再現性に関する注意

設定ファイルは会話で提示した構成を基に再構成したものであり、実際のリポジトリ内ファイルとの照合や本書からの再ビルドは未実施。WAS・Java のバージョンおよび画面表示結果は実際のコマンド出力と画面に基づく。ベースイメージの厳密な固定、HTTP ブラウザ表示の調査、利用条件の確認は残課題とする。
