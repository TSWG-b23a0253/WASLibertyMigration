# WASLibertyMigration

## 1. 概要

Struts 1.3.10 / Java 8 の既存 Web アプリケーションを対象に、WebSphere Application Server traditional から WebSphere Liberty へ移行し、さらに Eclipse Temurin Java 25 LTS へ実行環境を更新する段階的な検証プロジェクト。

アプリケーションサーバーの移行と Java の移行を分離し、同一 WAR を使用することで変更の影響を切り分ける。今回の範囲では Java ソース、Struts ライブラリ、Ant ビルド設定の Java 25 対応改修は行わない。

## 2. 移行ステップ

| 工程 | 検証環境 | 目的 | 状況 |
|---|---|---|---|
| [01-Basic-Project](01-Basic-Project/) | Tomcat 9.0.125 / Java 8 | 基準アプリケーションの構築 | 動作確認済み |
| [02-WAS-Traditional](02-WAS-Traditional/) | WAS traditional 9.0.5.29 / IBM Java 8 | 既存 WAS 環境の再現 | 動作確認済み |
| [03-WAS-Liberty](03-WAS-Liberty/) | WAS Liberty 26.0.0.11 / IBM Java 8 | アプリケーションサーバーの移行 | 起動確認済み |
| [04-Java-Migration](04-Java-Migration/) | WAS Liberty 26.0.0.11 / Temurin Java 25 | Java・JVM の移行 | 起動・JVM 設定確認済み |

```mermaid
flowchart TD
    A[01 Tomcat 9 / Java 8] --> B[02 WAS traditional / IBM Java 8]
    B --> C[03 WAS Liberty / IBM Java 8]
    C --> D[04 WAS Liberty / Temurin Java 25]
```

## 3. リポジトリ構成

```text
WASLibertyMigration/
├── README.md
├── .gitignore
├── 01-Basic-Project/
│   ├── README.md
│   └── struts1-sample/
│       ├── README.md
│       ├── build.xml
│       ├── build.properties
│       ├── src/
│       ├── lib/
│       ├── WebContent/
│       ├── build/                 # 生成物（Git 管理対象外）
│       └── dist/                  # 生成物（Git 管理対象外）
├── 02-WAS-Traditional/
│   ├── README.md
│   └── docker/
│       ├── Dockerfile
│       ├── compose.yaml
│       └── scripts/deploy.py
├── 03-WAS-Liberty/
│   ├── README.md
│   └── docker/
│       ├── Dockerfile
│       ├── compose.yaml
│       └── config/server.xml
└── 04-Java-Migration/
    ├── README.md
    └── docker/
        ├── Dockerfile
        ├── compose.yaml
        └── config/
            ├── server.xml
            └── jvm.options
```

## 4. 前提環境

- Windows 11 / WSL 2（Ubuntu 24.04）を想定
- Git、Docker Engine、Docker Compose v2
- Java 8 JDK、Apache Ant（WAR の作成用）
- Tomcat 9（01 のローカル検証を行う場合）
- Docker Hub および IBM Container Registry へのアクセス

02〜04 の実行用 Java は Docker イメージに含まれるため、ホストへの Java 25 のインストールは不要。

## 5. ビルド・起動手順

### 5.1 共通 WAR の作成

リポジトリルートから実行する。Ant の Java コンパイラ設定は実行端末の Java 8 JDK のパスに合わせる（WSL では Linux 用 JDK を使用）。

```bash
cd 01-Basic-Project/struts1-sample
ant
jar -cvf dist/struts1-sample.war -C dist/struts1-sample .
cd ../..
```

生成された `dist/struts1-sample.war` を 02〜04 の Docker ビルドで共通利用する。`build/` と `dist/` は Git 管理対象外のため、別端末では事前に生成する。

### 5.2 Docker 環境の起動

リポジトリルートから実行する。

```bash
docker compose -f 02-WAS-Traditional/docker/compose.yaml up --build -d
docker compose -f 03-WAS-Liberty/docker/compose.yaml up --build -d
docker compose -f 04-Java-Migration/docker/compose.yaml up --build -d
```

各 Compose プロジェクト名を分離しているため、3 環境を同時に起動できる。ホスト側ポートは重複しないように設定する。

```bash
docker ps
docker logs was-traditional
docker logs was-liberty-java8
docker logs was-liberty-java25
```

### 5.3 動作確認 URL

| 環境 | HTTP | HTTPS |
|---|---|---|
| 02 | [9082](http://localhost:9082/struts1-sample/) | [9443](https://localhost:9443/struts1-sample/) |
| 03 | [9081](http://localhost:9081/struts1-sample/) | [9444](https://localhost:9444/struts1-sample/) |
| 04 | [9083](http://localhost:9083/struts1-sample/) | [9445](https://localhost:9445/struts1-sample/) |

各環境でトップ画面および `/struts1-sample/hello.do` を確認する。期待する表示は `Hello Struts 1!`。HTTPS は検証用証明書のためブラウザで警告が出る場合がある。

WAS traditional 管理コンソール: https://localhost:9043/ibm/console

### 5.4 停止・削除

```bash
docker compose -f 04-Java-Migration/docker/compose.yaml down
docker compose -f 03-WAS-Liberty/docker/compose.yaml down
docker compose -f 02-WAS-Traditional/docker/compose.yaml down
```

## 6. 技術構成の比較

| 項目 | 02 | 03 | 04 |
|---|---|---|---|
| WAS | traditional 9.0.5.29 | Liberty 26.0.0.11 | Liberty 26.0.0.11 |
| Java | 1.8.0_513 | 1.8.0_513 | 25.0.5.1+2 LTS |
| Java 製品 | IBM SDK 8.0.8.76 | IBM SDK 8.0.8.76 | Eclipse Temurin |
| JVM | IBM J9 | IBM J9 | HotSpot |
| Java EE | 7 | 7 | 7 |
| Servlet / JSP | 3.1 / 2.3 | 3.1 / 2.3 | 3.1 / 2.3 |
| Struts | 1.3.10 | 1.3.10 | 1.3.10 |
| WAR | 共通 | 共通 | 共通 |

04 は IBM 公式の Semeru ベースイメージを利用し、`configure.sh` を Semeru で実行した後、Temurin を追加して `JAVA_HOME` と `PATH` を切り替える。OpenJ9 固有の `JAVA_TOOL_OPTIONS` は無効化する。IBM Semeru と Temurin の両方がイメージに残る構成である。

## 7. リソース比較（実測）

2026-12-24 の検証ログに基づく。04 はヒープ制限を追加する前の計測値。

| 項目 | 02 traditional / Java 8 | 03 Liberty / Java 8 | 04 Liberty / Java 25 |
|---|---:|---:|---:|
| イメージ DISK USAGE | 3.61GB | 1.13GB | 1.29GB |
| イメージ CONTENT SIZE | 1.50GB | 392MB | 386MB |
| メモリ使用量 | 324MiB | 218.1MiB | 582.4MiB |
| CPU 使用率 | 1.63% | 1.22% | 2.43% |
| PIDS | 159 | 161 | 182 |
| Liberty 起動時間 | 未計測 | 1.775秒 | 4.266秒 |
| Liberty アプリ起動時間 | 未計測 | 0.645秒 | 1.132秒 |

- 02 → 03：イメージ DISK USAGE 約68.7%削減、メモリ約32.7%削減。
- 02 → 04：イメージ DISK USAGE 約64.3%削減、メモリ約79.8%増加。
- 03 → 04：イメージ DISK USAGE 約14.2%増加、メモリ約2.67倍。

計測コマンド：

```bash
docker images
docker stats --no-stream was-traditional was-liberty-java8 was-liberty-java25
```

単発の計測結果であり、負荷試験ではない。起動後の経過時間、ベース OS、JVM、共有クラスキャッシュ、ヒープ設定等が異なるため、Java バージョン単独の性能差とは断定できない。イメージの共有レイヤーがあるため、各 DISK USAGE の合計は実際のディスク占有量と一致しない場合がある。

## 8. JVM チューニング（04）

`docker/config/jvm.options` に以下を設定済み。

```text
-Xms64m
-Xmx256m
```

| 項目 | 変更前 | 変更後 |
|---|---:|---:|
| 初期ヒープ | 248MiB | 64MiB |
| 最大ヒープ | 約3,962MiB | 256MiB |
| GC | G1GC | G1GC |
| コンテナメモリ使用量 | 582.4MiB | 未計測 |

変更前の稼働 JVM では committed 160MiB、used 約70.3MiB。最大ヒープは仮想アドレス空間の予約であり、物理メモリ使用量とは異なる。変更後の設定反映は `jcmd` で確認済み。

```bash
docker exec was-liberty-java25 java -version
docker exec was-liberty-java25 jcmd 1 VM.flags
docker exec was-liberty-java25 jcmd 1 GC.heap_info
```

256MiB はサンプル向け検証値であり、本番環境向けの推奨値ではない。

## 9. 発生した課題と対応

| 課題 | 対応 |
|---|---|
| WSL から Windows 用 javac のパスを参照して Ant ビルド失敗 | Linux 用 Java 8 JDK のパスへ変更 |
| Windows 側の 9080 ポート競合 | traditional のホスト側ポートを 9082 に変更 |
| SRVE0255E（仮想ホスト不一致） | default_host の Host Alias に `*:9082` を追加。再構築時にも適用されるよう deploy.py への組み込みを確認する |
| Compose の orphan 警告 | Compose プロジェクト名を分離 |
| Temurin 使用時の configure.sh 失敗 | Semeru で構成処理を実施後、Temurin へ切り替え |
| CWWKS9660E（ORB ユーザーレジストリー未設定） | ORB を使用しないサンプルではログの説明に従い許容。EJB 等の ORB 利用時は設定が必要 |
| jvm.options の COPY 失敗 | config/jvm.options を作成して再ビルド |
| build / dist が Git 管理対象 | .gitignore を修正し、git rm --cached で追跡対象から除外 |

## 10. 総括・残課題

今回の検証では、Struts 1.3.10 と Java EE 7 を維持し、同一の Java 8 ビルド済み WAR を WAS traditional、WAS Liberty Java 8、WAS Liberty Temurin Java 25 に展開する段階的な移行構成を実現した。Java 25 上で Liberty とアプリケーションの起動を確認し、JVM ヒープ設定も変更できた。

ただし、起動成功は業務機能全体の互換性や本番運用の保証を意味しない。以下は今後の検証対象とする。

- 03・04 のブラウザ動作確認結果の記録、業務機能・回帰試験
- JVM チューニング後のメモリ再計測、同一条件での負荷試験
- Temurin を組み込んだ IBM Liberty カスタムイメージの正式サポート可否およびライセンス条件の確認（BASE_ILAN は開発・限定的本番利用の条件あり）
- Java 25 によるコンパイル、依存ライブラリ・廃止 API の調査
- Struts 1 はサポート終了済みのため、脆弱性評価および将来的なフレームワーク刷新
- Docker イメージのバージョン・ダイジェスト固定、再現性の確認、証明書・認証・秘密情報の本番向け管理

本リポジトリは移行技術の検証を目的とし、そのまま本番環境へ適用することは想定しない。

## 11. 個別手順

- [01-Basic-Project](01-Basic-Project/README.md)
- [02-WAS-Traditional](02-WAS-Traditional/README.md)
- [03-WAS-Liberty](03-WAS-Liberty/README.md)
- [04-Java-Migration](04-Java-Migration/README.md)
