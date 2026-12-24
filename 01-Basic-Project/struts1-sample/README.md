# 01-Basic-Project

## 1. 概要

WAS traditionalからWAS Libertyへの移行検証に向けた、Struts1の基本プロジェクトを構築する。

本工程では、Java 8を使用したAntビルドおよびTomcatへのデプロイを行い、移行前のアプリケーションが正常に動作することを確認する。

## 2. 検証目的

- Struts1アプリケーションの基本動作確認
- Java 8によるコンパイル
- Antによるビルド環境の構築
- client.jarの生成
- デプロイ用ファイルの生成
- WARファイルを使用しないTomcatへのデプロイ
- ブラウザからの画面表示確認

## 3. 使用環境

| 項目 | 使用技術・製品 |
|---|---|
| OS | Ubuntu 24.04（WSL2） |
| Java | Java 8 |
| Webフレームワーク | Apache Struts 1 |
| ビルドツール | Apache Ant |
| アプリケーションサーバー | Apache Tomcat 9.0.125 |
| バージョン管理 | Git |

※ Dockerは使用しない。

## 4. ディレクトリ構成

```text
01-Basic-Project/
├── README.md
└── struts1-sample/
    ├── src/
    ├── WebContent/
    │   └── WEB-INF/
    │       └── lib/
    ├── lib/
    ├── build/
    │   └── ant/
    │       └── classes/
    ├── dist/
    │   ├── client.jar
    │   └── struts1-sample/
    ├── build.xml
    └── build.properties
```

※ buildおよびdistはAntビルド時に生成される。

## 5. 環境構築

### 5.1. 必要なパッケージのインストール

```bash
sudo apt update
sudo apt install -y ant curl wget unzip
```

### 5.2. Javaの確認

Java 8のJDKがインストールされていることを確認する。

```bash
java -version
javac -version
```

JDKのインストール先を確認する。

```bash
readlink -f $(which javac)
```

JAVA_HOMEを設定する。

```bash
export JAVA_HOME="$(dirname "$(dirname "$(readlink -f "$(which javac)")")")"
export PATH="$JAVA_HOME/bin:$PATH"
```

### 5.3. Antの確認

```bash
ant -version
```

### 5.4. Tomcatの配置

Tomcatを以下のディレクトリに配置する。

```text
~/opt/apache-tomcat-9.0.125/
```

環境変数を設定する。

```bash
export CATALINA_HOME="$HOME/opt/apache-tomcat-9.0.125"
```

## 6. Antビルド

### 6.1. プロジェクトディレクトリへの移動

```bash
cd ~/workspace/WASLibertyMigration/01-Basic-Project/struts1-sample
```

### 6.2. ビルド設定

build.propertiesのJava設定を実行環境に合わせて設定する。

```properties
# Java設定
compile.java.version=1.8
jdk.home=/usr/lib/jvm/temurin-8-jdk-amd64
encoding=UTF-8
```

※ jdk.homeは実際のJDKインストール先に合わせる。

Linux環境では、build.xmlのJavaコンパイラに以下を指定する。

```xml
executable="${jdk.home}/bin/javac"
```

### 6.3. ビルド実行

```bash
ant
```

JDKのパスを実行時に指定する場合：

```bash
ant -Djdk.home="$JAVA_HOME"
```

正常終了時：

```text
BUILD SUCCESSFUL
```

### 6.4. ビルド処理概要

| 処理 | 概要 |
|---|---|
| clean | 既存のビルド成果物を削除する |
| init | ビルド用ディレクトリを作成する |
| compile | Javaソースをコンパイルする |
| jar生成 | client.jarを生成する |
| デプロイ資材生成 | Webアプリケーション用ファイルを配置する |
| build | ビルド処理を完了する |

### 6.5. 成果物確認

```bash
ls -lh dist/
```

```text
dist/
├── client.jar
└── struts1-sample/
```

JARファイルの内容を確認する。

```bash
jar tf dist/client.jar
```

## 7. Tomcatへのデプロイ

### 7.1. デプロイ資材の配置

Antで生成したデプロイ用ディレクトリをTomcatのwebapps配下に配置する。

```bash
cp -r dist/struts1-sample "$CATALINA_HOME/webapps/"
```

WARファイルへの圧縮は行わず、展開済みWebアプリケーションとしてデプロイする。

### 7.2. Tomcatの起動

```bash
"$CATALINA_HOME/bin/catalina.sh" run
```

正常起動時：

```text
INFO: Server startup in [xxxx] milliseconds
```

### 7.3. ブラウザからのアクセス

Tomcat：

http://localhost:8080/

Struts1アプリケーション：

http://localhost:8080/struts1-sample/

### 7.4. Tomcatの停止

フォアグラウンド起動の場合：

```text
Ctrl + C
```

## 8. 再ビルドおよび再デプロイ

Tomcatを停止した状態で、以下のコマンドを実行する。

```bash
ant -Djdk.home="$JAVA_HOME"

rm -rf "$CATALINA_HOME/webapps/struts1-sample"

cp -r dist/struts1-sample "$CATALINA_HOME/webapps/"

"$CATALINA_HOME/bin/catalina.sh" run
```

既存のデプロイ資材を削除することで、不要になったクラスファイルやライブラリの残存を防止する。

## 9. Git管理方針

ソースコード、設定ファイルおよびビルド定義ファイルをGit管理対象とする。

ビルド時に生成される成果物はGit管理対象外とする。

.gitignoreの設定例：

```gitignore
build/
dist/
*.class
```

## 10. 検証結果

| 検証項目 | 結果 |
|---|---|
| Java 8環境構築 | OK |
| Antビルド | OK |
| client.jar生成 | OK |
| デプロイ資材生成 | OK |
| Tomcat起動 | OK |
| Struts1画面表示 | OK |

## 11. 次工程

本工程で構築したStruts1アプリケーションを使用し、WAS traditionalへのデプロイおよび動作確認を行う。

```text
01-Basic-Project
        ↓
02-WAS-Traditional
        ↓
WAS Libertyへの移行
        ↓
Javaバージョンの移行
```

アプリケーションサーバーとJavaのバージョンを段階的に変更することで、移行時に発生する問題の原因を切り分ける。