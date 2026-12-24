# -*- coding: utf-8 -*-

# Application name
APP_NAME = "struts1-sample"

# WAR file path
WAR_PATH = "/work/app/struts1-sample.war"

# Context root
CONTEXT_ROOT = "/struts1-sample"

# Deployment options
options = [
    "-appname", APP_NAME,
    "-contextroot", CONTEXT_ROOT,
    "-usedefaultbindings"
]

# Install application
print("Installing application: " + APP_NAME)

AdminApp.install(WAR_PATH, options)

# Save WAS configuration
AdminConfig.save()

# Deployment completed
print("Application deployment completed: " + APP_NAME)

# 仮想ホストの取得
virtualHost = AdminConfig.getid('/VirtualHost:default_host/')

# HTTP外部公開ポートのホストエイリアスを追加
AdminConfig.create(
    'HostAlias',
    virtualHost,
    [
        ['hostname', '*'],
        ['port', 9082]
    ]
)

# 構成情報の保存
AdminConfig.save()