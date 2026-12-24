# 03-WAS-Liberty

## 1. 目的

WAS traditional から IBM WebSphere Liberty へ、Java 8 および Struts 1 のソースを変更せずに移行する。同一 WAR を使用し、起動・デプロイ方式・リソース使用量を比較する。Java 25 への移行は次工程とする。

## 2. 検証環境

-   Windows 11 / WSL Ubuntu / Docker Compose
-   WAS traditional: 9.0.5.29
-   WAS Liberty: 26.0.0.11 (BASE_ILAN)
-   IBM Java: 1.8.0_513、SDK 8.0.8.76 (SR8 FP76)、IBM J9 VM 2.9
-   Java EE 7 / Servlet 3.1 / Struts 1

## 3. ディレクトリ構成

``` text
WASLibertyMigration/
├── 01-Basic-Project/struts1-sample/
│   ├── build.xml
│   └── dist/struts1-sample.war
├── 02-WAS-Traditional/docker/
│   ├── Dockerfile
│   ├── compose.yaml
│   └── scripts/deploy.py
└── 03-WAS-Liberty/
    ├── README.md
    └── docker/
        ├── Dockerfile
        ├── compose.yaml
        └── config/server.xml
```

## 4. WAR の作成

WSL 上で Java 8 と Ant を利用する。既存の build.xml が exploded WAR を生成する前提。

``` bash
cd ~/workspace/WASLibertyMigration/01-Basic-Project/struts1-sample
java -version
ant
jar -cvf dist/struts1-sample.war -C dist/struts1-sample .
```

## 5. Liberty の構築

``` bash
cd ~/workspace/WASLibertyMigration/03-WAS-Liberty/docker
mkdir -p config
docker pull icr.io/appcafe/websphere-liberty:kernel-java8-ibmjava-ubi
```

### Dockerfile

``` dockerfile
FROM icr.io/appcafe/websphere-liberty:kernel-java8-ibmjava-ubi
COPY --chown=1001:0 03-WAS-Liberty/docker/config/server.xml /config/server.xml
RUN features.sh
COPY --chown=1001:0 01-Basic-Project/struts1-sample/dist/struts1-sample.war /config/apps/struts1-sample.war
RUN configure.sh
```

### compose.yaml

``` yaml
name: was-liberty
services:
  was-liberty:
    image: struts1-was-liberty-java8:local
    build:
      context: ../..
      dockerfile: 03-WAS-Liberty/docker/Dockerfile
    container_name: was-liberty-java8
    hostname: was-liberty-java8
    ports:
      - "127.0.0.1:9081:9080"
      - "127.0.0.1:9444:9443"
```

### config/server.xml

``` xml
<?xml version="1.0" encoding="UTF-8"?>
<server description="Struts1 WAS Liberty Java8">
    <featureManager>
        <feature>javaee-7.0</feature>
    </featureManager>
    <httpEndpoint id="defaultHttpEndpoint" host="*" httpPort="9080" httpsPort="9443" />
    <webApplication id="struts1-sample" name="struts1-sample"
        location="struts1-sample.war" contextRoot="/struts1-sample" />
</server>
```

初回検証では `<keyStore id="defaultKeyStore" password="changeit" />` も記載していたが、イメージ既定のキーストア設定との競合ログが出たため、上記では省略する推奨構成とした。この変更後の再検証結果は未確認。Java EE 7 の ORB に関する CWWKS9660E は ORB を利用しない場合に限り無視できる。必要な場合はユーザーレジストリーを構成する。

### 起動・停止

``` bash
docker compose up --build -d
docker compose logs -f
# Ctrl+C でログ表示のみ終了
docker compose ps
docker compose stop
# 再起動
docker compose up -d
# コンテナ・ネットワーク削除（イメージは保持）
docker compose down
```

Compose のプロジェクト名を traditional と Liberty で分ける。旧コンテナと名前が競合する場合は、必要なデータを退避してから `docker rm -f was-liberty-java8` を実行する。別プロジェクトのコンテナを消す可能性があるため、安易に `--remove-orphans` を使わない。

## 6. 動作確認

  -----------------------------------------------------------------------------------------------------------------------
  用途                    traditional                                     Liberty
  ----------------------- ----------------------------------------------- -----------------------------------------------
  HTTP                    http://localhost:9082/struts1-sample/           http://localhost:9081/struts1-sample/

  HTTPS                   https://localhost:9443/struts1-sample/          https://localhost:9444/struts1-sample/

  Hello                   http://localhost:9082/struts1-sample/hello.do   http://localhost:9081/struts1-sample/hello.do

  管理コンソール          https://localhost:9043/ibm/console              対象外
  -----------------------------------------------------------------------------------------------------------------------

HTTPS は検証用証明書を使用する場合がある。本番では信頼できる証明書を設定する。

``` bash
docker exec was-liberty-java8 /opt/ibm/wlp/bin/productInfo version
docker exec was-liberty-java8 java -version
```

実測結果：

``` text
Product name: WebSphere Application Server
Product version: 26.0.0.11
Product edition: BASE_ILAN
java version "1.8.0_513"
Java(TM) SE Runtime Environment (build 8.0.8.76 - pxa6480sr8fp76-20261130_01(SR8 FP76))
IBM J9 VM (build 2.9, JRE 1.8.0 Linux amd64-64-Bit ...)
```

## 7. traditional の HTTP ポート競合対策

Windows の 9080 は NahimicService が待ち受けていた。WSL の curl は正常でも Edge では真っ白になった。

``` powershell
netstat -ano | findstr :9080
Get-Process -Id 8304,46424
```

PID は検証時の値であり、環境によって異なる。NahimicService を停止せず、traditional の compose.yaml を以下に変更する。

``` yaml
name: was-traditional
# services 配下の既存サービスに以下の ports を設定
# ports:
#   - "127.0.0.1:9043:9043"
#   - "127.0.0.1:9082:9080"
#   - "127.0.0.1:9443:9443"
```

9082 に変更後、SRVE0255E が発生した。Docker のポート転送後も Host ヘッダーは localhost:9082 のため、WAS の仮想ホストに登録が必要。

管理コンソールで Environment → Virtual hosts → default_host → Host Aliases → New を開き、Host Name `*`、Port `9082` を追加し、OK → Save。既存のエイリアスは保持する。

``` bash
docker restart was-traditional
```

9082 で画面表示成功を確認済み。

### Docker ビルドへの反映（推奨）

手動設定はコンテナ再作成で失われるため、既存の `scripts/deploy.py` の保存処理前に追加する。

``` python
virtualHost = AdminConfig.getid('/VirtualHost:default_host/')
aliases = AdminConfig.list('HostAlias', virtualHost).splitlines()
if not any(AdminConfig.showAttribute(a, 'hostname') == '*' and
           AdminConfig.showAttribute(a, 'port') == '9082' for a in aliases):
    AdminConfig.create('HostAlias', virtualHost,
                       [['hostname', '*'], ['port', '9082']])
AdminConfig.save()
```

上記は重複登録を防ぐ追加例。既存スクリプトの保存処理と統合する。自動設定の再ビルド検証は未確認。

``` bash
cd ~/workspace/WASLibertyMigration/02-WAS-Traditional/docker
docker compose down
docker compose up --build -d
```

## 8. リソース比較

2026年12月25日の検証ログに基づく。

``` bash
docker images
docker ps
docker stats --no-stream was-traditional was-liberty-java8
```

  項目                        traditional    Liberty   削減率
  ------------------------- ------------- ---------- --------
  公式イメージ DISK USAGE          3.44GB      755MB      ---
  構築後 DISK USAGE                3.61GB     1.13GB    68.7%
  構築後 CONTENT SIZE              1.50GB      392MB    73.9%
  メモリ使用量                   327.2MiB   217.9MiB    33.4%
  CPU 使用率                        1.41%      0.91%      ---
  PIDS                                144        163      ---
  BLOCK I/O 読込                       0B     60.8MB      ---
  BLOCK I/O 書込                    111MB     18.6MB      ---

Liberty 初回ビルド 53.5秒、2回目 43.6秒。初回ログのサーバー起動 1.775秒、アプリ起動 0.645秒。traditional の対応する起動時間は未計測。

起動直後の別計測では traditional 622.6MiB、Liberty 228.1MiB だったが、起動経過時間が異なるため比較の代表値には採用しない。

## 9. 検証上の注意事項

-   メモリ・CPU は単発の Docker 計測であり、負荷試験結果ではない。起動後の経過時間、アクセス数、JVM 設定を揃え、複数回計測すること。
-   BLOCK I/O は累積値であり、直接的な速度比較には使えない。
-   イメージ容量には OS や追加機能の差も含まれる。共有レイヤーがあるため、削除時の実際の空き容量とは異なる。
-   ベースイメージのタグは固定バージョンではない。再現性が必要なら digest を記録・固定する。
-   BASE_ILAN の利用条件は IBM のライセンスを確認する。本番利用が無条件で無償とは限らない。
-   Struts 1 はサポート終了済み。本検証は移行の技術検証であり、本番利用の安全性を保証しない。

## 10. 検証結果と次工程

  項目                                    結果
  --------------------------------------- ------------------------------
  同一 WAR の Liberty デプロイ・起動      成功
  IBM Java 8 の維持                       確認済み
  traditional と Liberty の並行稼働       成功
  traditional HTTP 9082 の画面表示        成功
  Liberty ブラウザ HTTP / HTTPS / Hello   最終確認結果未記録
  traditional 仮想ホスト設定の自動化      追加例提示済み・再検証未確認

次工程：04-Java-Migration にて Java 8 から Java 25 への移行を検証する。対応する Liberty イメージ、Java EE 7 機能の互換性、既存ライブラリの動作を確認する。
