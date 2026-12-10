# setgcl

`setgcl`は, Linux Traffic Controlを使用してTime-Sensitive Networking (TSN)対応Network Interface Card (NIC)へGate Control List (GCL)を設定するためのソフトウェアです。

## 版数履歴

|版数|日付|更新者|概要|
|---|---|---|---|
|0.1|2026/09/07|加藤|ドラフト版作成|
|1.0|2026/09/10|加藤|初版作成|

## 目次

- [setgcl](#setgcl)
  - [版数履歴](#版数履歴)
  - [目次](#目次)
  - [1. 用語](#1-用語)
  - [2. 概要](#2-概要)
  - [3. 前提条件](#3-前提条件)
    - [3.1 対応OS](#31-対応os)
    - [3.2 NIC](#32-nic)
    - [3.3 PTP](#33-ptp)
    - [3.4 必要なソフトウェア](#34-必要なソフトウェア)
    - [3.5 実行権限](#35-実行権限)
  - [4. 機能概要](#4-機能概要)
    - [4.1 利用者GCL設定の読み込み](#41-利用者gcl設定の読み込み)
    - [4.2 NICデバイスプロファイルの読み込み](#42-nicデバイスプロファイルの読み込み)
    - [4.3 設定内容の検証](#43-設定内容の検証)
    - [4.4 GCL設定値の生成](#44-gcl設定値の生成)
    - [4.5 GCLの適用](#45-gclの適用)
    - [4.6 タイムアウトと再試行](#46-タイムアウトと再試行)
    - [4.7 systemdからの実行](#47-systemdからの実行)
    - [4.8 コマンド補完](#48-コマンド補完)
  - [5. インストール](#5-インストール)
    - [5.1 RPMパッケージのインストール](#51-rpmパッケージのインストール)
    - [5.2 DEBパッケージのインストール](#52-debパッケージのインストール)
    - [5.3 インストールされる主要ファイル](#53-インストールされる主要ファイル)
  - [6. 実行方法](#6-実行方法)
    - [6.1 コマンド書式](#61-コマンド書式)
    - [6.2 コマンドラインオプション](#62-コマンドラインオプション)
    - [6.3 利用者GCL設定に含まれる全NICへ適用する実行例](#63-利用者gcl設定に含まれる全nicへ適用する実行例)
    - [6.4 1つのNICだけへ適用する実行例](#64-1つのnicだけへ適用する実行例)
    - [6.5 独自NICデバイスプロファイルを使用するNICへの実行例](#65-独自nicデバイスプロファイルを使用するnicへの実行例)
    - [6.6 コマンド補完](#66-コマンド補完)
  - [7. 利用者GCL設定](#7-利用者gcl設定)
    - [7.1 利用者GCL設定の役割](#71-利用者gcl設定の役割)
    - [7.2 設定項目一覧](#72-設定項目一覧)
    - [7.3 最小設定例](#73-最小設定例)
    - [7.4 複数NICへ同一GCLを適用する設定例](#74-複数nicへ同一gclを適用する設定例)
    - [7.5 既定GCL](#75-既定gcl)
    - [7.6 Traffic Classとgate mask](#76-traffic-classとgate-mask)
    - [7.7 cycle-time](#77-cycle-time)
    - [7.8 利用者GCL設定の検証条件](#78-利用者gcl設定の検証条件)
  - [8. NICデバイスプロファイル](#8-nicデバイスプロファイル)
    - [8.1 NICデバイスプロファイルの役割](#81-nicデバイスプロファイルの役割)
    - [8.2 標準NICデバイスプロファイル](#82-標準nicデバイスプロファイル)
    - [8.3 I225-LM用NICデバイスプロファイル](#83-i225-lm用nicデバイスプロファイル)
    - [8.4 独自NICデバイスプロファイル](#84-独自nicデバイスプロファイル)
    - [8.5 NICデバイスプロファイルの検証条件](#85-nicデバイスプロファイルの検証条件)
  - [9. 実行フロー](#9-実行フロー)
  - [10. タイムアウトと再試行](#10-タイムアウトと再試行)
    - [10.1 既定値](#101-既定値)
    - [10.2 再試行する条件](#102-再試行する条件)
    - [10.3 再試行しない条件](#103-再試行しない条件)
    - [10.4 最大試行回数](#104-最大試行回数)
  - [11. 終了コードとメッセージ](#11-終了コードとメッセージ)
    - [11.1 終了コード](#111-終了コード)
    - [11.2 出力先と出力形式](#112-出力先と出力形式)
    - [11.3 メッセージ一覧](#113-メッセージ一覧)
    - [11.4 利用者設定異常の詳細](#114-利用者設定異常の詳細)
  - [12. systemdとの連携](#12-systemdとの連携)
    - [12.1 概要](#121-概要)
    - [12.2 AlmaLinux 9.6](#122-almalinux-96)
    - [12.3 Ubuntu 24.04](#123-ubuntu-2404)
    - [12.4 利用者GCL設定の配置](#124-利用者gcl設定の配置)
    - [12.5 systemd service unitの有効化および起動](#125-systemd-service-unitの有効化および起動)
    - [12.6 状態確認](#126-状態確認)
    - [12.7 ログ確認](#127-ログ確認)
    - [12.8 PTP状態変化後の動作](#128-ptp状態変化後の動作)
  - [13. 検証ポイント](#13-検証ポイント)
    - [13.1 `setgcl`コマンドの確認](#131-setgclコマンドの確認)
    - [13.2 対象NICの確認](#132-対象nicの確認)
    - [13.3 GCLの適用](#133-gclの適用)
    - [13.4 TAPRIO設定の確認](#134-taprio設定の確認)
    - [13.5 systemd service unitの確認](#135-systemd-service-unitの確認)
  - [14. トラブルシューティング](#14-トラブルシューティング)
  - [15. 注意事項](#15-注意事項)
  - [16. 参考資料](#16-参考資料)
    - [16.1 公式ドキュメント](#161-公式ドキュメント)
  - [付録A. パッケージ生成手順](#付録a-パッケージ生成手順)
    - [A.1 概要](#a1-概要)
    - [A.2 前提条件](#a2-前提条件)
    - [A.3 RPMパッケージ生成手順](#a3-rpmパッケージ生成手順)
    - [A.4 DEBパッケージ生成手順](#a4-debパッケージ生成手順)
    - [A.5 makeターゲット一覧](#a5-makeターゲット一覧)
    - [A.6 生成物](#a6-生成物)
    - [A.7 留意事項](#a7-留意事項)


## 1. 用語

本書で使用する用語を以下に示します。
略称を使用しない用語については, 略称列に `-` を記載します。

| 正式名称 | 略称 | 意味 |
| --- | --- | --- |
| Time-Sensitive Networking | TSN | Ethernetを使用するネットワークで, 通信する時刻や通信に要する時間を制御するための技術群です。 |
| Gate Control List | GCL | Traffic Classごとに送信を許可する時間帯と, その状態を継続する時間を順番に記載した一覧です。 |
| Traffic Class | TC | 送信するデータを送信制御の単位に分類するための区分です。 |
| Time-Aware Shaper | TAS | 時刻に基づいてTraffic Classごとの送信可否を切り替える送信制御方式です。 |
| Time-Aware Priority Shaper | TAPRIO | Linux Traffic Controlが提供する, 時刻に基づいてTraffic Classごとの送信可否を制御するqdiscです。 |
| Network Interface Card | NIC | サーバ等をEthernetなどのネットワークへ接続するためのハードウェアです。 |
| Linux OS | - | 無償で利用可能な基本ソフトウェアの一種です。 |
| Linux Traffic Control | - | Linux OSでデータの送信方法を制御するための機能です。 |
| queueing discipline | qdisc | Linux Traffic Controlにおいて, データの送信順序や送信方法を制御する仕組みです。 |
| base-time | - | TAPRIOがGCLに従った送信制御を開始する基準時刻です。 |
| cycle-time | - | GCLに含まれる全ての時間区間を一巡するために必要な時間です。 |
| full-offload | - | TAPRIOによる時刻に基づく送信制御をNICへ委譲して実行する方式です。 |
| NICデバイスプロファイル | - | `setgcl`で使用する用語です。NIC固有のTraffic Class数, 送信キューとの対応関係およびTAPRIOの動作条件を記載した設定ファイルです。 |
| インターフェースグループ | - | `setgcl`で使用する用語です。同一のGCLおよび`tc`コマンド実行条件を共有する1つ以上のNICをまとめた単位です。 |
| YAML Ain't Markup Language | YAML | 構造化データを人間が読みやすい形式で表現するためのデータ形式です。本書では`setgcl`の設定ファイル形式として使用します。 |
| JSON Schema | - | JSON形式のデータ構造, 型, 必須項目等の制約を記述するための仕様です。本コマンドではYAML設定ファイルから読み込んだデータの検証に使用します。 |
| Intel Ethernet Controller I225-LM | I225-LM | Intelが提供するEthernet用NICコントローラです。Version 1では標準NICデバイスプロファイルの対象とします。 |
| systemd | - | Linuxディストリビューションのシステム管理を担うソフトウェア群です。 |
| systemd service unit | - | systemdがサービスの起動, 停止および状態管理を行う単位, またはその設定を記載したファイルです。 |
| Precision Time Protocol | PTP | IEEE 1588で標準化された, ネットワーク上のクロックを高精度に同期するためのプロトコルです。 |
| `ptp-wait-ready`コマンド | `ptp-wait-ready` | PTPを利用可能な状態へ到達するまで待機するコマンドです。 |
| `setgcl`コマンド | `setgcl` | 利用者GCL設定とNICデバイスプロファイルからTAPRIOの設定を生成し, 対象NICへGCLを適用する本パッケージのコマンドです。 |
| `tc`コマンド | `tc` | Linux Traffic Controlの設定および状態確認に使用するコマンドです。 |
| `ip`コマンド | `ip` | Linux OSのネットワークインターフェースや通信経路等を設定および確認するコマンドです。 |
| `systemctl`コマンド | `systemctl` | systemd service unitの有効化, 起動, 停止および状態確認に使用するコマンドです。 |
| `journalctl`コマンド | `journalctl` | systemdが管理するログを参照するコマンドです。 |
| RPMパッケージ | RPM | RPM Package Manager形式で作成したソフトウェア配布用ファイルです。本プロジェクトではAlmaLinux 9.6向けパッケージに使用します。 |
| DEBパッケージ | DEB | Debian系Linuxディストリビューションで使用するソフトウェア配布用ファイルです。本プロジェクトではUbuntu 24.04向けパッケージに使用します。 |
| `dnf`コマンド | `dnf` | AlmaLinux 9.6でRPMパッケージの導入や削除を行うコマンドです。 |
| `apt`コマンド | `apt` | Ubuntu 24.04でDEBパッケージの導入や削除を行うコマンドです。 |
| Docker | - | ソフトウェアの実行環境をコンテナとして作成および実行するソフトウェアです。本プロジェクトではRPMパッケージおよびDEBパッケージの構築に使用します。 |
| GNU Make | - | Makefileに記載した規則に従って処理を実行するソフトウェアです。本プロジェクトではソースおよびパッケージの構築に使用します。 |
| GNU Bash | Bash | コマンドを入力してLinux OSへ操作を指示するためのソフトウェアです。本パッケージでは`setgcl`コマンドの入力補完に対応します。 |
| bash-completion | - | Bashでコマンド名や引数の入力候補を表示するための補完定義を読み込むソフトウェアです。 |
| Z shell | Zsh | コマンドを入力してLinux OSへ操作を指示するためのソフトウェアです。本パッケージでは`setgcl`コマンドの入力補完に対応します。 |
| コマンド補完 | - | コマンド名やオプション値の入力途中で, 入力可能な候補を表示または補う機能です。 |
| 終了コード | - | コマンドの終了結果を呼び出し元へ数値で通知する値です。`0`は正常終了を示し, `0`以外は異常または割込みによる終了を示します。 |
| 標準出力 | - | コマンドが通常の実行結果を出力するために使用する出力先です。 |
| 標準エラー出力 | - | コマンドが診断情報や異常内容を出力するために使用する出力先です。 |
| ログ | - | 実行中に発生した処理状況や異常の内容を記録した情報です。 |
| ログレベル | - | ログを重要度によって分類する値です。本コマンドでは`DEBUG`, `INFO`, `WARNING`, `ERROR`を使用します。 |

## 2. 概要

利用者はYAML形式の利用者GCL設定に1つ以上のインターフェースグループを指定します。各インターフェースグループには, 同一のGCLおよび`tc`コマンド実行条件を共有する1つ以上のNICを指定します。

同一のインターフェースグループに含まれるNICは同じGCLを共有しますが, NICデバイスプロファイルはNICごとに指定できます。このため, 同一のGCLを適用する複数NICの一部が異なるNICで構成される場合にも対応できます。

`setgcl`は, 利用者GCL設定とNICごとのNICデバイスプロファイルからTAPRIOへ指定する設定を生成し, `tc`コマンドを使用して対象NICへ適用します。`--interface`を指定しない場合は利用者GCL設定に含まれる全NICを対象とし, `--interface`を指定した場合は指定したNICだけを対象とします。

利用者GCL設定には, GCLとして必要になる送信可能なTraffic Classと各時間区間の長さを記載します。TAPRIOへ指定するgate maskは, 利用者が指定したTraffic Classから`setgcl`が生成します。cycle-timeは, GCLに含まれる各時間区間の合計値から`setgcl`が算出します。

NIC固有のTraffic Class数, Traffic Classと送信キューの対応関係, full-offloadの設定およびデータ長補正に使用する値は, NICデバイスプロファイルで管理します。利用者はこれらのNIC固有値をインターフェースグループのGCL設定へ重複して記載する必要はありません。

Version 1では, I225-LM用のNICデバイスプロファイルを標準で提供し, TAPRIOのfull-offloadを使用してGCLをNICへ設定します。

`setgcl`はPTPによる時刻同期およびPTPを利用可能な状態へ到達するまでの待機を行いません。PTPを利用可能な状態へ到達するまでの待機には`ptp-wait-ready`コマンドを使用します。systemdから`setgcl`を起動する場合は, `ptp-wait-ready`コマンドが正常終了した後に対象NICへGCLを適用します。

## 3. 前提条件

### 3.1 対応OS

Version 1では以下のLinux OSを対象とします。

- AlmaLinux 9.6
- Ubuntu 24.04 LTS

RPMパッケージはAlmaLinux 9.6向けに提供し, DEBパッケージはUbuntu 24.04向けに提供します。

### 3.2 NIC

標準NICデバイスプロファイルを使用する場合は, I225-LMを使用してください。

対象NICおよび対象NICを制御するLinux OSの機能がTAPRIOのfull-offloadを使用できる状態である必要があります。また, 対象NICがLinux OS上のネットワークインターフェースとして認識されている必要があります。

Version 1では, NICの識別情報に基づくNICデバイスプロファイルの自動選択は行いません。利用者GCL設定の各NICに`device_profile`または`device_profile_file`を指定してNICデバイスプロファイルを選択します。両方を省略した場合は`intel-i225-lm`を使用します。

### 3.3 PTP

GCLを適用する前に, 対象NICで使用するPTPが後続処理を開始可能な状態へ到達している必要があります。

`setgcl`はPTPの状態を検証しません。systemdから実行する場合は, `ptp-wait-ready`コマンドとの依存関係によって, PTPを利用可能な状態へ到達した後に`setgcl`コマンドを実行します。

PTPを利用可能な状態と判定する条件については, `ptp-wait-ready`のドキュメントを参照してください。

### 3.4 必要なソフトウェア

`setgcl`の実行にはPython 3.9以降を使用します。

RPMパッケージまたはDEBパッケージを使用して導入する場合は, パッケージに定義した依存関係に従って必要なソフトウェアを導入してください。

`setgcl`は主として以下のソフトウェアを使用します。

- Python 3.9以降
- PyYAML
- jsonschema
- Linux Traffic Control
- systemd

### 3.5 実行権限

`setgcl`コマンドは, 対象NICのqdiscを変更できる権限を持つ利用者として実行してください。

本書のコマンド例では, 必要な権限を付与するために`sudo`を使用します。

## 4. 機能概要

### 4.1 利用者GCL設定の読み込み

`setgcl`コマンドは, YAML形式の利用者GCL設定から1つ以上のインターフェースグループを読み込みます。

各インターフェースグループには, グループ名, 対象NIC一覧, GCLおよび`tc`コマンド実行条件を指定します。同一のインターフェースグループに含まれるNICはGCLおよび実行条件を共有します。

利用者GCL設定には必須項目と省略可能な項目があります。省略可能な項目には`setgcl`の既定値を適用します。

### 4.2 NICデバイスプロファイルの読み込み

`setgcl`コマンドは, 対象NICごとにTAPRIOを設定するために必要なNIC固有値をNICデバイスプロファイルから読み込みます。

各NICでは, パッケージに含まれる標準NICデバイスプロファイルを`device_profile`で名前指定する方法と, 任意のNICデバイスプロファイルファイルを`device_profile_file`で指定する方法を使用できます。両方は同時に指定できません。

`device_profile`および`device_profile_file`をいずれも指定しないNICには, 標準NICデバイスプロファイル`intel-i225-lm`を使用します。

Version 1ではI225-LM用のNICデバイスプロファイルを標準で提供します。

### 4.3 設定内容の検証

`setgcl`コマンドは, GCLを対象NICへ適用する前に利用者GCL設定, 対象NICごとのNICデバイスプロファイルおよび両者の組み合わせを検証します。

`--interface`を指定しない場合は, 利用者GCL設定に含まれる全NICについて検証します。`--interface`を指定した場合は, 指定したNICとそのNICが属するインターフェースグループについて検証します。

以下の条件に該当する場合は, 対象NICへGCLを適用せず異常終了します。

- 必須設定項目が存在しない。
- 定義されていない設定項目が存在する。
- 設定値のデータ型が不正である。
- 設定値が許容範囲外である。
- インターフェースグループ名が利用者GCL設定内で重複している。
- NIC名が複数のインターフェースグループに重複して指定されている。
- 1つのNICに`device_profile`と`device_profile_file`が同時に指定されている。
- `--interface`で指定したNICが利用者GCL設定に存在しない。
- GCLに指定されたTraffic Classが対象NICのNICデバイスプロファイルで使用可能な範囲外である。
- NICデバイスプロファイルのTraffic Class構成と送信キュー構成に不整合がある。
- 対象NICがLinux OS上に存在しない。

複数NICへ適用する場合は, 適用対象となる全NICの設定内容, NICデバイスプロファイルとの相関およびNICの存在を確認してから最初の`tc`コマンドを実行します。事前に検出可能な異常が1件でも存在する場合は, いずれのNICにもGCLを適用しません。

### 4.4 GCL設定値の生成

利用者GCL設定では, インターフェースグループごとにGCLの各時間区間について送信を許可するTraffic Classと, その状態を継続する時間を指定します。

`setgcl`コマンドは, 指定されたTraffic ClassからTAPRIOへ渡すgate maskを生成します。同一のインターフェースグループに含まれるNICには同一のGCLからgate maskおよびcycle-timeを生成しますが, TAPRIOのNIC固有値はNICごとのNICデバイスプロファイルから取得します。

Traffic Class `n` に対応する値を `2^n` とし, 複数のTraffic Classを指定した場合はそれぞれの値を合計してgate maskを生成します。

送信を許可するTraffic Classには空の一覧を指定できます。空の一覧を指定した場合はgate maskを0とし, 当該時間区間では全てのTraffic Classに対してgateを閉じます。

cycle-timeは, GCLに含まれる全ての時間区間の長さを合計して算出します。利用者はcycle-timeを利用者GCL設定へ指定しません。

### 4.5 GCLの適用

設定内容の検証に成功した場合, `setgcl`コマンドは対象NICごとに利用者GCL設定とNICデバイスプロファイルからTAPRIOの設定を生成し, `tc qdisc replace`を使用してGCLを適用します。

`--interface`を指定しない場合は, 利用者GCL設定に記載されたインターフェースグループの順序と, 各グループ内のNICの記載順序に従って適用します。`--interface`を指定した場合は指定したNICだけへ適用します。

複数NICへの適用中に`tc`コマンドが異常終了した場合は, そのNICで処理を停止し, 後続NICへGCLを適用しません。既に正常終了したNICについては設定を元へ戻しません。

GCLを適用する前に`tc qdisc del`による既存qdiscの削除は行いません。

### 4.6 タイムアウトと再試行

`tc`コマンドの実行にはタイムアウトを設定します。

`tc`コマンドの実行がタイムアウトした場合は, 対象NICが属するインターフェースグループの`execution`に指定された最大試行回数まで同じNICへのGCL適用を再試行します。再試行するまでの待機時間も同じ`execution`から取得します。

再試行はNIC単位で行います。あるNICが再試行後に正常終了した場合は次の対象NICへ進みます。

`tc`コマンドが実行を完了して0以外の終了状態を返した場合は再試行せず異常終了します。

### 4.7 systemdからの実行

`setgcl`パッケージは, NIC単位でGCLを適用するための`setgcl@.service`を提供します。

systemdから実行する場合はNIC名をsystemd service unitのinstance名として指定します。全NICの設定を含む共通の利用者GCL設定を`--config`へ指定し, instance名を`--interface`へ指定して対象NICだけを選択します。

`setgcl@.service`は, 対象NICに対応する`ptp-wait-ready`コマンドが正常終了した後にGCLを適用します。インターフェースグループは設定共有の単位であり, systemd service unitのinstance単位には使用しません。

### 4.8 コマンド補完

BashおよびZshで`setgcl`コマンドを入力する際に, コマンドラインオプション, 利用者GCL設定ファイルおよびNIC名の候補を提示するコマンド補完を提供します。

`--config`にはYAMLファイルを候補として提示し, `--interface`には実行ノードの`/sys/class/net`に存在するNIC名を候補として提示します。コマンド補完は利用者GCL設定の内容を解析しないため, `--interface`候補が利用者GCL設定に含まれていることの検証は`setgcl`コマンド本体で行います。

## 5. インストール

### 5.1 RPMパッケージのインストール

AlmaLinux 9.6ではRPMパッケージを使用します。

RPMパッケージを導入する場合は, 配布されたRPMファイルを対象ノードへ配置し, 以下のコマンドを実行します。

```console
sudo dnf install ./setgcl-<版数>-<リリース>.noarch.rpm
```

RPMパッケージを導入すると, `setgcl`コマンド, systemd service unit, 標準NICデバイスプロファイルおよびBash/Zsh用コマンド補完定義がインストールされます。

パッケージのインストール時には`setgcl@.service`を自動的に有効化または起動しません。利用者GCL設定を配置した後に必要なinstanceを有効化してください。

### 5.2 DEBパッケージのインストール

Ubuntu 24.04ではDEBパッケージを使用します。

DEBパッケージを導入する場合は, 配布されたDEBファイルを対象ノードへ配置し, 以下のコマンドを実行します。

```console
sudo apt install ./setgcl_<版数>-<リビジョン>_all.deb
```

DEBパッケージを導入すると, `setgcl`コマンド, systemd service unit, 標準NICデバイスプロファイルおよびBash/Zsh用コマンド補完定義がインストールされます。

パッケージのインストール時には`setgcl@.service`を自動的に有効化または起動しません。

### 5.3 インストールされる主要ファイル

利用者が運用時に使用する主要ファイルを以下に示します。

| パス | 用途 |
| --- | --- |
| `/usr/bin/setgcl` | GCLを対象NICへ適用するコマンドです。 |
| `/etc/setgcl/` | 利用者GCL設定を配置するディレクトリです。 |
| `/usr/share/setgcl/device-profiles/intel-i225-lm.yaml` | I225-LM用の標準NICデバイスプロファイルです。 |
| `/usr/lib/systemd/system/setgcl@.service` | NIC単位で`setgcl`コマンドを実行するsystemd service unitです。 |
| `/usr/share/bash-completion/completions/setgcl` | Bash用のコマンド補完定義です。 |
| `/usr/share/zsh/site-functions/_setgcl` | RPMパッケージで導入するZsh用のコマンド補完定義です。 |
| `/usr/share/zsh/vendor-completions/_setgcl` | DEBパッケージで導入するZsh用のコマンド補完定義です。 |

## 6. 実行方法

### 6.1 コマンド書式

`setgcl`コマンドの書式を以下に示します。

```text
setgcl --config FILE [--interface NIC] [--verbose]

setgcl --help
setgcl --version
```

### 6.2 コマンドラインオプション

| オプション | 必須 | 既定値 | 意味 |
| --- | --- | --- | --- |
| `--config FILE` | 必須 | なし | 利用者GCL設定を指定します。 |
| `--interface NIC` | 任意 | なし | 利用者GCL設定に含まれるNICのうち, GCLを適用する1つのNICを指定します。省略した場合は設定に含まれる全NICを対象とします。 |
| `--verbose` | 任意 | 無効 | `DEBUG`レベルの診断メッセージを追加して標準エラー出力へ出力します。 |
| `--help` | 任意 | - | コマンドの使用方法を表示して終了します。 |
| `--version` | 任意 | - | `setgcl`の版数を表示して終了します。 |

NICデバイスプロファイルはコマンドラインでは指定せず, 利用者GCL設定の各NICに`device_profile`または`device_profile_file`で指定します。

### 6.3 利用者GCL設定に含まれる全NICへ適用する実行例

`/etc/setgcl/setgcl.yaml`に記載された全NICへGCLを適用する場合は, 以下を実行します。

```console
sudo setgcl --config /etc/setgcl/setgcl.yaml
```

コマンドは全対象NICの設定内容およびNICの存在を事前検証した後, 設定ファイルに記載された順序でGCLを適用します。

### 6.4 1つのNICだけへ適用する実行例

`/etc/setgcl/setgcl.yaml`に含まれる`tsnnic0`だけへGCLを適用する場合は, 以下を実行します。

```console
sudo setgcl \
    --config /etc/setgcl/setgcl.yaml \
    --interface tsnnic0
```

`--interface`で指定したNICが利用者GCL設定に存在しない場合は, GCLを適用せず異常終了します。

### 6.5 独自NICデバイスプロファイルを使用するNICへの実行例

独自NICデバイスプロファイルは, 7章に示す利用者GCL設定の対象NICへ`device_profile_file`として指定します。設定後は標準NICデバイスプロファイルを使用するNICと同じコマンド書式で実行します。

例えば`tsnnic2`に独自NICデバイスプロファイルが指定されている場合は, 以下を実行します。

```console
sudo setgcl \
    --config /etc/setgcl/setgcl.yaml \
    --interface tsnnic2
```

独自NICデバイスプロファイルを使用する場合は, 対象NICの仕様およびLinux Traffic Controlが要求する値を確認してから設定してください。

### 6.6 コマンド補完

Bashでは`bash-completion`が有効である場合に, `setgcl`コマンドの補完定義を自動的に読み込みます。Zshでは補完機能を有効にした環境で`_setgcl`補完関数を使用します。

コマンド補完で提示する候補を以下に示します。

| 入力位置 | 提示する候補 |
| --- | --- |
| オプション名 | `--config`, `--interface`, `--verbose`, `--version`, `-h`, `--help` |
| `--config`の値 | `.yaml`または`.yml`の利用者GCL設定ファイルおよび候補ファイルへ到達するためのディレクトリ |
| `--interface`の値 | 実行ノードの`/sys/class/net`に存在するNIC名 |

`--config FILE`と`--config=FILE`, `--interface NIC`と`--interface=NIC`の両形式で補完を使用できます。`--interface`候補はLinux OS上に存在するNICを示すものであり, 利用者GCL設定に含まれるNICだけには限定しません。利用者GCL設定との一致は`setgcl`コマンド実行時に検証します。

## 7. 利用者GCL設定

### 7.1 利用者GCL設定の役割

利用者GCL設定は, `setgcl`コマンドが1つ以上のNICへ適用するGCLと, 各NICで使用するNICデバイスプロファイルを記載するYAMLファイルです。

利用者GCL設定には1つ以上のインターフェースグループを記載します。1つのインターフェースグループに含まれるNICは同一のGCLおよび`tc`コマンド実行条件を共有します。NICデバイスプロファイルはNICごとに指定します。

1つの利用者GCL設定に複数のインターフェースグループを記載できるため, 同一ノード上で異なるGCLを使用するNIC群を分けて管理できます。

systemdから`setgcl`コマンドを起動する場合は, ノード上の全NICに共通する以下の利用者GCL設定を使用します。

```text
/etc/setgcl/setgcl.yaml
```

systemd service unitのinstance名で対象NICを選択するため, NICごとに利用者GCL設定ファイルを分割しません。

### 7.2 設定項目一覧

| 変数名 | 意味 | 既定値 | 設定例 |
| --- | --- | --- | --- |
| `version` | 利用者GCL設定の形式の版数です。 | なし | `1` |
| `interface_groups` | インターフェースグループの一覧です。 | なし | - |
| `interface_groups[].name` | インターフェースグループを識別する名前です。 | なし | `k8sworker0101` |
| `interface_groups[].interfaces` | 同一のGCLと実行条件を共有するNICの一覧です。 | なし | - |
| `interface_groups[].interfaces[].name` | GCLを適用するNIC名です。 | なし | `tsnnic0` |
| `interface_groups[].interfaces[].device_profile` | パッケージに含まれる標準NICデバイスプロファイル名です。 | `device_profile_file`未指定時に`intel-i225-lm` | `intel-i225-lm` |
| `interface_groups[].interfaces[].device_profile_file` | 任意のNICデバイスプロファイルファイルです。 | なし | `/etc/setgcl/device-profiles/another-nic.yaml` |
| `interface_groups[].taprio.base_time_ns` | グループ内のNICで共有するGCLの基準時刻をナノ秒で指定します。 | `0` | `0` |
| `interface_groups[].taprio.schedule` | グループ内のNICで共有するGCLの各時間区間を記載する一覧です。 | 7.5節に示す3エントリ | - |
| `interface_groups[].taprio.schedule[].open_traffic_classes` | 対象時間区間で送信を許可するTraffic Classの一覧です。 | 7.5節参照 | `[0, 1]` |
| `interface_groups[].taprio.schedule[].interval_ns` | 対象時間区間を継続する時間をナノ秒で指定します。 | 7.5節参照 | `300000` |
| `interface_groups[].execution.command_timeout_seconds` | グループ内の各NICで`tc`コマンド1回の実行を待つ最大時間を秒で指定します。 | `5.0` | `5.0` |
| `interface_groups[].execution.max_attempts` | グループ内の各NICで最初の実行を含む最大試行回数を指定します。 | `3` | `3` |
| `interface_groups[].execution.retry_interval_seconds` | グループ内の各NICでタイムアウト後に次の試行まで待機する時間を秒で指定します。 | `1.0` | `1.0` |

`device_profile`と`device_profile_file`は同一NICに同時に指定できません。両方を省略した場合は`intel-i225-lm`を使用します。

### 7.3 最小設定例

既定GCLと既定NICデバイスプロファイルを使用して`tsnnic0`へ設定する場合の最小設定例を以下に示します。

```yaml
1: version: 1
2: interface_groups:
3:   - name: k8sworker0101
4:     interfaces:
5:       - name: tsnnic0
```

| 行番号 | 設定値 | 有効になる動作 | 設定背景(未設定時/誤設定時の問題と防止理由) |
| --- | --- | --- | --- |
| 1 | `version: 1` | 利用者GCL設定の形式としてVersion 1を使用します。 | 未設定時は設定形式を判定できず, 異なる値を指定した場合は対応していない設定形式を誤って処理するおそれがあるため, Version 1であることを明示します。 |
| 2-5 | `interface_groups`, `name: k8sworker0101`, `interfaces`, `name: tsnnic0` | `k8sworker0101`というインターフェースグループを作成し, `tsnnic0`をGCL適用対象にします。 | インターフェースグループまたはNICが未設定の場合は適用対象を決定できません。重複したグループ名またはNIC名を指定すると設定の所属関係が曖昧になるため, 一意な名前を指定します。 |

`taprio`および`execution`を省略すると, 7.5節に示す既定GCLおよび10章に示す既定の実行条件を使用します。`device_profile`および`device_profile_file`を省略した`tsnnic0`には`intel-i225-lm`を使用します。

設定適用後の検証コマンドと期待結果は, 13.3節および13.4節を参照してください。

### 7.4 複数NICへ同一GCLを適用する設定例

4つのNICで同一のGCLと実行条件を共有し, `tsnnic0`および`tsnnic1`には標準I225-LM用NICデバイスプロファイルを, `tsnnic2`および`tsnnic3`には同一の独自NICデバイスプロファイルを使用する設定例を以下に示します。

```yaml
1: version: 1
2: interface_groups:
3:   - name: k8sworker0101
4:     interfaces:
5:       - name: tsnnic0
6:         device_profile: intel-i225-lm
7:       - name: tsnnic1
8:         device_profile: intel-i225-lm
9:       - name: tsnnic2
10:         device_profile_file: /etc/setgcl/device-profiles/another-nic.yaml
11:       - name: tsnnic3
12:         device_profile_file: /etc/setgcl/device-profiles/another-nic.yaml
13:     taprio:
14:       base_time_ns: 0
15:       schedule:
16:         - open_traffic_classes: [0, 1]
17:           interval_ns: 300000
18:         - open_traffic_classes: [0, 2, 3]
19:           interval_ns: 200000
20:         - open_traffic_classes: [0, 3]
21:           interval_ns: 500000
22:     execution:
23:       command_timeout_seconds: 5.0
24:       max_attempts: 3
25:       retry_interval_seconds: 1.0
```

| 行番号 | 設定値 | 有効になる動作 | 設定背景(未設定時/誤設定時の問題と防止理由) |
| --- | --- | --- | --- |
| 1 | `version: 1` | 利用者GCL設定の形式としてVersion 1を使用します。 | 未設定時は設定形式を判定できず, 異なる値を指定した場合は対応していない設定形式を誤って処理するおそれがあるため, Version 1であることを明示します。 |
| 2-4 | `interface_groups`, `name: k8sworker0101`, `interfaces` | `k8sworker0101`グループに属するNICでGCLと実行条件を共有します。 | グループを分けずにNICごとへ同一GCLを重複記載すると設定差異が発生し得るため, 同一GCLを使用するNICを同じグループへまとめます。 |
| 5-8 | `tsnnic0`, `tsnnic1`, `device_profile: intel-i225-lm` | `tsnnic0`と`tsnnic1`にI225-LM用NICデバイスプロファイルを使用します。 | NICに合わないNICデバイスプロファイルを指定するとTraffic Class数や送信キュー構成が一致しないため, NICに対応するprofileを指定します。 |
| 9-12 | `tsnnic2`, `tsnnic3`, `device_profile_file: /etc/setgcl/device-profiles/another-nic.yaml` | `tsnnic2`と`tsnnic3`に同一の独自NICデバイスプロファイルを使用します。 | 異なる種類のNICへI225-LM用設定を適用することを防ぐため, 対象NIC用に作成したprofileファイルを明示します。 |
| 13-21 | `taprio`配下の`base_time_ns`と`schedule` | グループ内の4 NICに同一の3区間GCLを設定します。 | `taprio`を省略した場合は既定GCLを使用します。明示指定する場合に時間区間やTraffic Classを誤設定するとグループ内の全NICへ誤ったGCLが適用されるため, GCL設計値と一致する内容を指定します。 |
| 16-17 | `open_traffic_classes: [0, 1]`, `interval_ns: 300000` | 最初の300000ナノ秒ではTraffic Class 0および1の送信を許可します。 | Traffic Classまたは継続時間を誤設定すると最初の時間区間の送信可否が設計値と一致しないため, GCL設計値と一致する組み合わせを指定します。 |
| 18-19 | `open_traffic_classes: [0, 2, 3]`, `interval_ns: 200000` | 次の200000ナノ秒ではTraffic Class 0, 2および3の送信を許可します。 | Traffic Classまたは継続時間を誤設定すると2番目の時間区間の送信可否が設計値と一致しないため, GCL設計値と一致する組み合わせを指定します。 |
| 20-21 | `open_traffic_classes: [0, 3]`, `interval_ns: 500000` | 最後の500000ナノ秒ではTraffic Class 0および3の送信を許可します。 | Traffic Classまたは継続時間を誤設定すると3番目の時間区間の送信可否が設計値と一致しないため, GCL設計値と一致する組み合わせを指定します。 |
| 22-25 | `execution`配下の3項目 | グループ内の各NICについて`tc`コマンドを最大5秒待機し, タイムアウト時は最大3回まで1秒間隔で試行します。 | 未設定時は既定値を使用します。値を短くしすぎると正常処理をタイムアウトとして扱い, 試行回数や待機時間を過大にすると異常時の終了が遅れるため, 実行環境に適した値を指定します。 |

設定適用後の検証コマンドと期待結果は, 13.3節および13.4節を参照してください。

### 7.5 既定GCL

各インターフェースグループで`taprio.schedule`を省略した場合は, 以下のGCLを使用します。

| エントリ | 送信を許可するTraffic Class | 継続時間 |
| ---: | --- | ---: |
| 1 | 0, 1 | 300000 ns |
| 2 | 0, 2, 3 | 200000 ns |
| 3 | 0, 3 | 500000 ns |

base-timeの既定値は0ナノ秒です。

cycle-timeは各エントリの継続時間から以下のように算出します。

```text
300000 + 200000 + 500000 = 1000000 ns
```

したがって, 既定GCLのcycle-timeは1000000ナノ秒です。

### 7.6 Traffic Classとgate mask

利用者GCL設定ではgate maskを直接指定しません。

`setgcl`コマンドは, 各インターフェースグループの`open_traffic_classes`に記載したTraffic Class番号からgate maskを算出します。

例えば以下の設定を指定します。

```yaml
1: open_traffic_classes: [0, 2, 3]
```

| 行番号 | 設定値 | 有効になる動作 | 設定背景(未設定時/誤設定時の問題と防止理由) |
| --- | --- | --- | --- |
| 1 | `open_traffic_classes: [0, 2, 3]` | 対象時間区間でTraffic Class 0, 2および3の送信を許可し, gate maskとして`0x0d`を生成します。 | 未設定時は対象時間区間の送信可否を決定できません。Traffic Classを誤設定すると意図しない通信を許可または抑止するため, GCL設計値に従って指定します。 |

設定適用後のgate maskの検証コマンドと期待結果は, 13.4節を参照してください。

Traffic Class 0, 2および3に対応する値を合計します。

```text
2^0 + 2^2 + 2^3
= 1 + 4 + 8
= 13
= 0x0d
```

この場合, TAPRIOへ渡すgate maskは`0x0d`です。

全てのTraffic Classに対してgateを閉じる時間区間を設定する場合は, 空の一覧を指定します。

```yaml
1: open_traffic_classes: []
2: interval_ns: 100000
```

| 行番号 | 設定値 | 有効になる動作 | 設定背景(未設定時/誤設定時の問題と防止理由) |
| --- | --- | --- | --- |
| 1-2 | `open_traffic_classes: []`, `interval_ns: 100000` | 100000ナノ秒の間, 全てのTraffic Classに対してgateを閉じます。 | Traffic Class一覧を空にすることで全送信を抑止する時間区間を明示します。継続時間を誤設定すると全送信を抑止する時間が設計値と一致しないため, GCL設計値に従って指定します。 |

設定適用後のgate maskの検証コマンドと期待結果は, 13.4節を参照してください。

この場合のgate maskは0です。

### 7.7 cycle-time

利用者GCL設定にはcycle-timeを指定する項目を設けません。

`setgcl`コマンドは, 各インターフェースグループの`taprio.schedule`に記載された全ての`interval_ns`を合計してcycle-timeを算出します。

この方式により, GCLの各時間区間の合計値とcycle-timeを別々に設定した場合に発生する値の不整合を防止します。

### 7.8 利用者GCL設定の検証条件

利用者GCL設定は以下の条件を満たす必要があります。

- `version`が`1`であること。
- `interface_groups`に1件以上のインターフェースグループが存在すること。
- 各`interface_groups[].name`が空でなく, 利用者GCL設定内で重複していないこと。
- 各`interface_groups[].interfaces`に1件以上のNICが存在すること。
- 各`interface_groups[].interfaces[].name`が空でなく, 利用者GCL設定全体で重複していないこと。
- 同一NICで`device_profile`と`device_profile_file`を同時に指定していないこと。
- `device_profile`および`device_profile_file`を両方省略した場合は`intel-i225-lm`を使用すること。
- 各`interface_groups[].taprio.base_time_ns`が0以上`9223372036854775807`以下であること。
- 各`interface_groups[].taprio.schedule`に1件以上のエントリが存在すること。
- 各`open_traffic_classes`に同じTraffic Class番号が重複していないこと。
- 各`open_traffic_classes`に指定するTraffic Class番号が0以上であること。
- 各`open_traffic_classes`に指定するTraffic Class番号が, 同じインターフェースグループに属する全NICのNICデバイスプロファイルの`num_tc`未満であること。
- 各`interval_ns`が1以上`4294967295`以下であること。
- 各インターフェースグループの全`interval_ns`を合計したcycle-timeが`2147483647`ナノ秒以下であること。
- 各`execution.command_timeout_seconds`が0より大きいこと。
- 各`execution.max_attempts`が1以上であること。
- 各`execution.retry_interval_seconds`が0以上であること。

検証条件を満たさない場合は, 対象NICへGCLを適用せず異常終了します。複数NICを対象とする場合は, 全対象NICの検証に成功してからGCL適用を開始します。

`interval_ns`はiproute2およびLinux kernelのTAPRIOインターフェースで32 bit符号なし整数として扱われるため, `4294967295`を上限とします。setgclは`cycle-time`を明示指定せず全`interval_ns`の合計をLinux kernelへ算出させる方式であり, Linux kernelはこの算出値が`INT_MAX`を超える場合にTAPRIO設定を拒否するため, cycle-timeの上限を`2147483647`ナノ秒とします。`base_time_ns`はTAPRIOインターフェースで64 bit符号付き整数として扱われるため, setgclが許可する0以上の範囲では`9223372036854775807`を上限とします。

Linux kernelは実行時のリンク速度から最小Ethernet frameの送信に必要な時間も算出し, `interval_ns`がその時間より短い場合はTAPRIO設定を拒否します。この値はリンク速度に依存するため, setgclの静的な利用者GCL設定検証では`interval_ns >= 1`までを確認し, リンク速度依存の条件は`tc qdisc replace`実行時のkernel検証へ委譲します。

## 8. NICデバイスプロファイル

### 8.1 NICデバイスプロファイルの役割

NICデバイスプロファイルは, NIC固有のTAPRIO設定を利用者GCL設定から分離して管理するためのYAMLファイルです。

NICデバイスプロファイルには, Traffic Class数, 通信の優先度とTraffic Classの対応関係, Traffic Classと送信キューの対応関係, full-offloadの指定およびデータ長補正に使用する値を記載します。

### 8.2 標準NICデバイスプロファイル

Version 1では以下のNICデバイスプロファイルを標準で提供します。

| プロファイル名 | 対象NIC |
| --- | --- |
| `intel-i225-lm` | I225-LM |

利用者GCL設定のNICで`device_profile`および`device_profile_file`を省略した場合は, `intel-i225-lm`を使用します。

### 8.3 I225-LM用NICデバイスプロファイル

I225-LM用NICデバイスプロファイルの主要な設定値を以下に示します。

| 設定 | 値 | 意味 |
| --- | --- | --- |
| `num_tc` | `4` | 使用するTraffic Class数です。 |
| `map` | `3 3 3 3 2 1 0 0 3 3 3 3 3 3 3 3` | 通信の優先度をTraffic Classへ対応付けます。 |
| `queues` | `1@0 1@1 1@2 1@3` | 4つのTraffic Classを4つの送信キューへ対応付けます。 |
| `flags` | `0x2` | TAPRIOのfull-offloadを使用します。 |
| `stab.mtu` | `2048` | データ長補正に使用する最大データ長です。 |
| `stab.tsize` | `128` | データ長補正表の大きさです。 |
| `stab.overhead` | `24` | Ethernetで考慮する追加データ長です。 |
| `stab.linklayer` | `ethernet` | Ethernet用のデータ長計算を使用します。 |

### 8.4 独自NICデバイスプロファイル

標準NICデバイスプロファイルとは異なるNICを使用する場合は, 対象NIC用のNICデバイスプロファイルを作成し, 利用者GCL設定の対象NICに`device_profile_file`で指定できます。

例えば`tsnnic2`と`tsnnic3`で同一の独自NICデバイスプロファイルを使用する場合は, 7.4節に示すように両NICへ同じ`device_profile_file`を指定します。

独自NICデバイスプロファイルでは, 対象NICが提供するTraffic Class数, 送信キュー構成およびTAPRIOの対応機能に従って値を指定してください。

### 8.5 NICデバイスプロファイルの検証条件

NICデバイスプロファイルは以下の条件を満たす必要があります。

- 設定形式の版数がVersion 1であること。
- プロファイル名が空でないこと。
- `num_tc`が1以上16以下であること。
- `map`が16個の値を持つこと。
- `map`に指定された各値が0以上`num_tc`未満であること。
- `queues`のエントリ数が`num_tc`と一致すること。
- 各送信キューの個数が1以上であること。
- 各送信キューの開始位置が0以上であること。
- 送信キューの範囲が相互に重複しないこと。
- Version 1で使用するfull-offloadの指定が有効であること。
- `stab.mtu`が1以上であること。
- `stab.tsize`が1以上であること。
- Version 1で使用するlink layerがEthernetであること。

利用者GCL設定とNICデバイスプロファイルを組み合わせた結果に不整合がある場合も, 対象NICへGCLを適用せず異常終了します。

## 9. 実行フロー

`setgcl`コマンドの実行フローを以下に示します。

```mermaid
flowchart TD
    A["利用者GCL設定を読み込む"] --> B["対象NICを選択する"]
    B --> C["対象NICごとのNICデバイスプロファイルを読み込む"]
    C --> D["全対象NICの設定内容と相関を検証する"]
    D --> E["全対象NICの存在を確認する"]
    E --> F["NICごとのgate mask, cycle-time, TAPRIO設定を生成する"]
    F --> G["記載順にtc qdisc replaceを実行する"]
    G --> H{"実行結果"}
    H -->|成功| I["次の対象NICへ進む"]
    I --> G
    H -->|全NIC完了| J["正常終了する"]
    H -->|異常| K["後続NICへ適用せず異常終了する"]
```

`--interface`を指定した場合は, 対象NICの選択結果を1件に限定して以降の処理を実行します。

設定内容の検証または対象NICの確認で異常を検出した場合は, `tc`コマンドを1回も実行せず異常終了します。

複数NICへの適用中に`tc`コマンドで異常を検出した場合は後続NICへ進みません。既に正常終了したNICのTAPRIO設定は元へ戻しません。

## 10. タイムアウトと再試行

### 10.1 既定値

`tc`コマンドの実行に使用するインターフェースグループごとの既定値を以下に示します。

| 項目 | 設定項目 | 既定値 |
| --- | --- | ---: |
| 1回の実行を待つ最大時間 | `interface_groups[].execution.command_timeout_seconds` | 5.0秒 |
| 最大試行回数 | `interface_groups[].execution.max_attempts` | 3回 |
| 再試行までの待機時間 | `interface_groups[].execution.retry_interval_seconds` | 1.0秒 |

### 10.2 再試行する条件

`tc`コマンドの実行が対象NICの属するインターフェースグループの`execution.command_timeout_seconds`を超えてタイムアウトした場合のみ再試行します。

同じNICへのGCL適用について, `execution.max_attempts`に達するまで`tc qdisc replace`を再実行します。

### 10.3 再試行しない条件

`tc`コマンドが実行を完了して0以外の終了状態を返した場合は再試行しません。

対象NICが存在しない場合, 設定値に不整合がある場合, または`tc`コマンドを実行できない場合についても再試行しません。

### 10.4 最大試行回数

`interface_groups[].execution.max_attempts`には各NICの最初の実行を含みます。

既定値が3の場合は, 最初の実行と最大2回の再試行を行います。

全ての試行がタイムアウトした場合は異常終了します。

## 11. 終了コードとメッセージ

### 11.1 終了コード

`setgcl`は異常原因を呼び出し元から識別できるように以下の終了コードを使用します。

| 終了コード | 意味 | 発生条件 | 利用者の対処 |
| ---: | --- | --- | --- |
| `0` | 正常終了 | 全対象NICへのGCL適用が正常終了した。 | 追加の対処は不要です。必要に応じて13章の手順でTAPRIO設定を確認してください。 |
| `2` | コマンドライン書式異常 | 必須オプションが指定されていない, 未知のオプションが指定された, またはオプションの値が不足している。 | 標準エラー出力に表示された使用方法と異常内容を確認し, 6章のコマンド書式に従って再実行してください。 |
| `10` | 利用者設定異常 | 利用者GCL設定, 利用者指定NICデバイスプロファイル, NICデバイスプロファイル名, または設定間の組み合わせに異常がある。 | `Configuration error:`に続く詳細を確認し, 7章または8章の仕様に従って設定を修正してください。 |
| `11` | 対象NIC不存在 | GCL適用対象として選択されたNICがLinux OS上に存在しない。 | NIC名とLinux OS上のNICを確認し, 利用者GCL設定または`--interface`の指定を修正してください。 |
| `20` | `tc`起動失敗 | `tc`コマンドを起動できない。 | `tc`コマンドの導入状態および実行権限を確認してください。 |
| `21` | `tc`実行異常 | `tc`コマンドが0以外の終了状態を返した。 | 出力された`tc`コマンドの終了状態および標準エラー出力を確認し, TAPRIO設定, NICデバイスプロファイルおよびNICの対応機能を確認してください。 |
| `22` | `tc`タイムアウト | `tc`コマンドが設定された最大試行回数まで全てタイムアウトした。 | `command_timeout_seconds`, `max_attempts`および対象NICとLinux OSの状態を確認してください。 |
| `99` | 内部異常 | パッケージに含まれる資源に異常がある, または`setgcl`内部で想定していない異常が発生した。 | ログを保存してください。パッケージ資源異常の場合はパッケージの再導入後に再実行し, 再現する場合は管理者へ連絡してください。 |
| `130` | 割込み | 実行中に利用者から割込みを受けた。 | 意図した割込みであれば追加の対処は不要です。意図しない場合は実行環境を確認してください。 |

### 11.2 出力先と出力形式

通常のGCL適用処理では, GCL適用結果を表すデータを標準出力へ出力しません。`--help`および`--version`の表示結果は標準出力へ出力します。

通常の診断メッセージおよび異常メッセージは標準エラー出力へ以下の形式で出力します。

```text
<ログレベル> setgcl: <メッセージ>
```

例えば`tsnnic0`へのGCL適用に成功した場合は以下を出力します。

```text
INFO setgcl: GCL applied successfully: interface=tsnnic0
```

`--verbose`を指定しない場合は`INFO`, `WARNING`, `ERROR`レベルのメッセージを出力します。`--verbose`を指定した場合は, これらに加えて`DEBUG`レベルのメッセージを出力します。

`tc`コマンドの標準出力および標準エラー出力の扱いを以下に示します。

| `tc`コマンドの出力 | `setgcl`コマンドの動作 |
| --- | --- |
| 正常終了時の標準出力 | 利用者へ出力しません。 |
| 正常終了時の標準エラー出力 | 利用者へ出力しません。 |
| 0以外で終了した場合の標準出力 | 利用者へ出力しません。 |
| 0以外で終了した場合の標準エラー出力 | 空でない場合は`setgcl`コマンドの異常メッセージへ付加します。 |

systemdから実行した場合は, systemd journalが標準エラー出力を収集します。`setgcl@<NIC>.service`のログ確認方法は12.7節を参照してください。

### 11.3 メッセージ一覧

`setgcl`コマンドが出力するメッセージを以下に示します。`<...>`は実行時の値へ置換される部分です。

| レベル | 発生条件 | メッセージ形式 | 終了コード |
| --- | --- | --- | ---: |
| `INFO` | 対象NICの存在確認に成功した | `Network interface exists: <NIC>` | - |
| `DEBUG` | `tc`コマンドを実行する | `Executing: <tcコマンドライン>` | - |
| `WARNING` | `tc`コマンドがタイムアウトし, 再試行する | `tc command timed out, retrying: interface=<NIC> attempt=<試行回数>/<最大試行回数>` | - |
| `INFO` | 対象NICへのGCL適用に成功した | `GCL applied successfully: interface=<NIC>` | - |
| `ERROR` | 利用者設定に異常がある | `Configuration error: <詳細>` | `10` |
| `ERROR` | 対象NICが存在しない | `Network interface does not exist: <NIC>` | `11` |
| `ERROR` | `tc`コマンドを起動できない | `Failed to execute <tcコマンドライン>: <詳細>` | `20` |
| `ERROR` | `tc`コマンドが0以外で終了し, 標準エラー出力がない | `tc command failed for interface <NIC> with exit status <終了状態>` | `21` |
| `ERROR` | `tc`コマンドが0以外で終了し, 標準エラー出力がある | `tc command failed for interface <NIC> with exit status <終了状態>: <tc標準エラー出力>` | `21` |
| `ERROR` | 最大試行回数まで`tc`コマンドがタイムアウトした | `tc command timed out for interface <NIC> after <試行回数> attempts with <タイムアウト秒数>s timeout` | `22` |
| `ERROR` | パッケージに含まれるSchemaまたは標準NICデバイスプロファイルに異常がある | `Package resource error: <詳細>` | `99` |
| `ERROR` | GCL適用処理で分類されていない異常を検出した | `Unexpected setgcl error: <詳細>` | `99` |
| `ERROR` | 利用者から割込みを受けた | `Interrupted` | `130` |
| `ERROR` | その他の想定外内部異常を検出した | `Unexpected internal error: <詳細>` | `99` |
| `DEBUG` | コマンドライン解析完了後の処理を終了する | `setgcl finished` | - |

メッセージ形式中の可変部分を以下に示します。

| 表記 | 意味 |
| --- | --- |
| `<NIC>` | 処理対象のNIC名です。 |
| `<tcコマンドライン>` | `setgcl`コマンドが実行しようとした`tc`コマンドと引数です。 |
| `<試行回数>` | 現在または完了した`tc`コマンドの試行回数です。 |
| `<最大試行回数>` | `max_attempts`で指定した最大試行回数です。 |
| `<タイムアウト秒数>` | `command_timeout_seconds`で指定した1回の待機時間です。 |
| `<終了状態>` | `tc`コマンドが返した0以外の終了状態です。 |
| `<tc標準エラー出力>` | `tc`コマンドが標準エラー出力へ出力した内容です。 |
| `<詳細>` | 異常原因についてLinux OS, 設定検証処理または内部処理から得た追加情報です。 |

`Unexpected internal error: <詳細>`を出力する場合は, 原因調査に必要な例外の詳細情報を続けて標準エラー出力へ出力します。

### 11.4 利用者設定異常の詳細

終了コード`10`で終了する利用者設定異常では, 以下の形式で異常内容を出力します。

```text
ERROR setgcl: Configuration error: <詳細>
```

`<詳細>`で通知する主な異常分類を以下に示します。外部ライブラリまたはLinux OSから取得する異常内容は実行環境により異なる場合があります。

| 分類 | メッセージ形式または例 | 確認対象 |
| --- | --- | --- |
| 利用者GCL設定ファイル読込異常 | `Failed to read configuration file <ファイル>: <詳細>` | `--config`で指定したファイルの存在, 読み取り権限および内容を確認してください。 |
| YAML構文異常 | `<ファイル>:<行>:<列>: YAML syntax error: <詳細>` | 表示されたファイルの行および列を確認してください。 |
| 空の設定ファイル | `<ファイル>: configuration file is empty` | 利用者GCL設定の内容を確認してください。 |
| 複数YAML文書 | `<ファイル>: exactly one YAML document is required` | 1つの利用者GCL設定ファイルにYAML文書を1つだけ記載してください。 |
| JSON Schema検証異常 | `Configuration validation failed:`に続けて1件以上の検証結果を出力する | 7章または8章の設定項目, 型および必須条件を確認してください。 |
| 未知の標準NICデバイスプロファイル | `Unknown built-in device profile: <名前>` | 対象NICの`device_profile`を確認してください。 |
| `--interface`指定異常 | `Interface <NIC> is not defined in interface_groups` | `--interface`で指定したNICと利用者GCL設定の`interface_groups[].interfaces[].name`を確認してください。 |
| NICデバイスプロファイル指定競合 | `Interface <NIC> must not specify both device_profile and device_profile_file` | 対象NICでは`device_profile`または`device_profile_file`の一方だけを指定してください。 |
| GCLとNICデバイスプロファイルの不整合 | `... contains Traffic Class <番号>, but device profile ... supports values from ...` | `open_traffic_classes`と対象NICのNICデバイスプロファイルを確認してください。 |
| cycle-time範囲異常 | `interface group <名前> cycle-time must be at most ...` | 対象インターフェースグループの各`interval_ns`を確認してください。 |
| `tc`コマンド実行条件異常 | `command_timeout_seconds`, `max_attempts`または`retry_interval_seconds`に関する詳細 | `execution`の各設定値を確認してください。 |

JSON Schema検証で1件以上の異常を検出した場合は, 以下の形式でファイル名, 行, 列, 設定項目および検証内容を出力します。複数の異常を検出した場合は, 1回の実行で複数行を出力する場合があります。

```text
ERROR setgcl: Configuration error: Configuration validation failed:
<ファイル>:<行>:<列>: <設定項目>: <検証内容>
...
```

## 12. systemdとの連携

### 12.1 概要

`setgcl`パッケージは, NIC単位でGCLを適用するための`setgcl@.service`を提供します。

1つのsystemd service unit instanceは1つのNICに対応します。インターフェースグループは利用者GCL設定内でGCLと実行条件を共有する単位であり, systemd service unitのinstance単位には使用しません。

例えば以下のinstanceを起動します。

```text
setgcl@tsnnic0.service
```

このinstanceでは共通の利用者GCL設定を読み込み, `--interface tsnnic0`によって`tsnnic0`だけを選択します。

```text
setgcl --config /etc/setgcl/setgcl.yaml --interface tsnnic0
```

`setgcl@.service`は`Type=oneshot`および`RemainAfterExit=yes`を使用します。GCLの適用に成功して`setgcl`コマンドが終了した後も, systemd上では`active (exited)`を維持します。

### 12.2 AlmaLinux 9.6

AlmaLinux 9.6では, `ptp-wait-ready`をノード単位のsystemd service unitとして使用します。

起動関係を以下に示します。

```mermaid
flowchart TD
    A["ptp4l.service"] --> B["ptp-wait-ready.service"]
    B --> C["setgcl@tsnnic0.service"]
```

`setgcl@tsnnic0.service`は`ptp-wait-ready.service`が正常終了した後に起動し, 共通設定から`tsnnic0`だけを選択してGCLを適用します。

### 12.3 Ubuntu 24.04

Ubuntu 24.04では, PTPおよびPTPの準備完了確認をNIC単位のsystemd service unitとして使用します。

起動関係を以下に示します。

```mermaid
flowchart TD
    A["ptp4l@tsnnic0.service"] --> B["ptp-wait-ready@tsnnic0.service"]
    B --> C["setgcl@tsnnic0.service"]
```

`setgcl@tsnnic0.service`は`ptp-wait-ready@tsnnic0.service`が正常終了した後に起動し, 共通設定から`tsnnic0`だけを選択してGCLを適用します。

### 12.4 利用者GCL設定の配置

systemdから起動する全NICで共通して使用する利用者GCL設定を以下へ配置します。

```text
/etc/setgcl/setgcl.yaml
```

`tsnnic0`だけを含む最小設定の内容は7.3節を参照してください。複数NICで同一GCLを共有する設定は7.4節を参照してください。

### 12.5 systemd service unitの有効化および起動

`tsnnic0`用のsystemd service unitを有効化して起動する場合は以下を実行します。

```console
sudo systemctl enable --now setgcl@tsnnic0.service
```

正常にGCLを適用すると, systemd service unitは`active (exited)`になります。

同じ利用者GCL設定に含まれる他のNICもsystemdから適用する場合は, NICごとに対応するinstanceを有効化します。

### 12.6 状態確認

`tsnnic0`用のsystemd service unitの状態を確認する場合は以下を実行します。

```console
systemctl status setgcl@tsnnic0.service --no-pager
```

正常時は`setgcl@tsnnic0.service`が`active (exited)`であることを確認します。

### 12.7 ログ確認

`tsnnic0`用のsystemd service unitのログを確認する場合は以下を実行します。

```console
journalctl -u setgcl@tsnnic0.service -b --no-pager
```

GCLの適用が正常終了した場合は`INFO setgcl: GCL applied successfully: interface=tsnnic0`が記録されていることを確認します。その他のメッセージは11章を参照してください。

### 12.8 PTP状態変化後の動作

`setgcl`コマンドはGCLの適用後に常駐しません。

また, `ptp-wait-ready`コマンドはPTPを利用可能な状態へ到達するまでの待機を行うコマンドであり, 正常終了後にPTP状態を継続監視しません。

このため, `setgcl`コマンドの正常終了後にPTP状態が変化した場合でも, GCLを自動的に削除または再設定しません。

## 13. 検証ポイント

### 13.1 `setgcl`コマンドの確認

`setgcl`コマンドがインストールされていることを確認する場合は以下を実行します。

```console
setgcl --version
```

`setgcl`の版数が表示され, コマンドが正常終了することを確認します。

### 13.2 対象NICの確認

`tsnnic0`がLinux OS上に存在することを確認する場合は以下を実行します。

```console
ip link show dev tsnnic0
```

`tsnnic0`のネットワークインターフェース情報が表示されることを確認します。

### 13.3 GCLの適用

`/etc/setgcl/setgcl.yaml`に記載されたGCLを`tsnnic0`へ適用する場合は以下を実行します。

```console
sudo setgcl --config /etc/setgcl/setgcl.yaml --interface tsnnic0
```

終了コードが`0`であり, 標準エラー出力へ以下のメッセージが出力されることを確認します。

```text
INFO setgcl: GCL applied successfully: interface=tsnnic0
```

### 13.4 TAPRIO設定の確認

`tsnnic0`へ適用されたTAPRIO設定を確認する場合は以下を実行します。

```console
tc -d qdisc show dev tsnnic0
```

既定GCLを使用した場合は, 対象NICのroot qdiscとしてTAPRIOが表示され, 以下の内容と対応する設定が確認できることを確認します。

```text
num_tc 4
flags 0x2
base-time 0
cycle-time 1000000
sched-entry S 0x03 300000
sched-entry S 0x0d 200000
sched-entry S 0x09 500000
```

表示形式は使用する`tc`コマンドの版数により異なる場合があります。

### 13.5 systemd service unitの確認

`tsnnic0`用のsystemd service unitの状態を確認する場合は以下を実行します。

```console
systemctl is-enabled setgcl@tsnnic0.service
systemctl is-active setgcl@tsnnic0.service
systemctl status setgcl@tsnnic0.service --no-pager
```

有効化済みの場合は`systemctl is-enabled`が`enabled`を表示し, GCLの適用に成功した場合は`systemctl is-active`が`active`を表示することを確認します。

`systemctl status`では`active (exited)`であることを確認します。

## 14. トラブルシューティング

想定される主なトラブルと対処方法を以下に示します。

| 状態 | 終了コード | 主な原因 | 対処 |
| --- | ---: | --- | --- |
| 利用者GCL設定を読み込めない | `10` | ファイルが存在しない, または読み取り権限がない | `--config`に指定したファイルの存在, 権限および内容を確認してください。 |
| 利用者GCL設定の検証に失敗する | `10` | 必須項目の不足, 未知の設定項目, 型の不一致または値の不整合がある | 11.4節の詳細メッセージと7章の設定項目および検証条件に従って設定を修正してください。 |
| Traffic Classの検証に失敗する | `10` | NICデバイスプロファイルの`num_tc`以上のTraffic Classを指定している | `open_traffic_classes`を対象NICで使用可能な範囲へ修正してください。 |
| 対象NICが存在しない | `11` | `interface_groups[].interfaces[].name`または`--interface`に指定したNIC名がLinux OS上に存在しない | `ip`コマンドでNIC名を確認し, 利用者GCL設定または`--interface`の指定を修正してください。 |
| NICデバイスプロファイルを読み込めない | `10` | NICに指定した`device_profile`名または`device_profile_file`のファイルパスが不正である | 利用者GCL設定の対象NICに指定した`device_profile`または`device_profile_file`を確認してください。 |
| `tc`コマンドを実行できない | `20` | Linux Traffic Controlが導入されていない, または実行権限がない | `tc`コマンドの導入状態と実行権限を確認してください。 |
| `tc`コマンドが0以外で終了する | `21` | TAPRIO設定値, NICの対応機能または実行環境に問題がある | 11.3節のメッセージに含まれる`tc`コマンドの終了状態および標準エラー出力を確認し, NICデバイスプロファイルと対象NICの仕様を確認してください。 |
| `tc`コマンドが繰り返しタイムアウトする | `22` | `tc`コマンドまたはLinux OS側の処理が所定時間内に完了していない | `command_timeout_seconds`および`max_attempts`を確認するとともに, Linux OSおよび対象NICの状態を確認してください。 |
| パッケージ資源または内部処理に異常がある | `99` | パッケージに含まれるSchemaや標準NICデバイスプロファイルに異常がある, または想定外の内部異常が発生した | ログを保存してください。パッケージ資源異常の場合はパッケージの再導入後に再実行し, 再現する場合は管理者へ連絡してください。 |
| `setgcl@<NIC名>.service`が`failed`になる | `10`, `11`, `20`, `21`, `22`, `99`, `130`, または`setgcl`コマンド未実行 | 利用者GCL設定, PTPの準備状態またはGCL適用処理に異常がある | `systemctl`コマンドと`journalctl`コマンドでservice unitの状態とログを確認してください。`setgcl`コマンドが実行されている場合は, 11章の終了コードとメッセージに従って原因を確認してください。 |

終了コードとメッセージ形式は11章を参照してください。

## 15. 注意事項

本ソフトウェアを使用する際は以下に留意してください。

- Version 1ではLinux Traffic ControlのTAPRIO full-offloadを対象とします。
- Version 1ではTAPRIOをLinux OS上だけで処理する方式を対象としません。
- Version 1で標準提供するNICデバイスプロファイルはI225-LM用です。
- Version 1ではNICの識別情報からNICデバイスプロファイルを自動選択しません。各NICで`device_profile`または`device_profile_file`を指定します。
- 1つの利用者GCL設定に複数のインターフェースグループと複数NICを記載できます。
- 同一のインターフェースグループに含まれるNICはGCLと実行条件を共有しますが, NICデバイスプロファイルはNICごとに指定します。
- NIC名は利用者GCL設定全体で一意にします。
- cycle-timeはGCLに記載した全ての`interval_ns`から自動的に算出します。
- PTPを利用可能な状態へ到達するまでの待機は`setgcl`の機能ではありません。
- `setgcl`の正常終了後はPTP状態を継続監視しません。
- `setgcl`を停止または無効化しても, 既に対象NICへ適用したTAPRIOのqdiscを自動的に削除しません。
- 複数NICへの適用途中で異常終了した場合も, 既に正常終了したNICのTAPRIO設定を自動的に元へ戻しません。
- 独自NICデバイスプロファイルを使用する場合は, 対象NICおよびLinux Traffic Controlの仕様を確認して設定してください。
- パッケージのインストールだけではGCLを適用しません。利用者GCL設定を作成した後に`setgcl`コマンドまたはsystemd service unitを起動してください。

## 16. 参考資料

### 16.1 公式ドキュメント

1. Linux Traffic Controlおよび`tc`コマンド: [iproute2 tc(8)](https://git.kernel.org/pub/scm/network/iproute2/iproute2.git/tree/man/man8/tc.8)
2. TAPRIO, GCL, Traffic Class, base-time, cycle-timeおよびfull-offload: [iproute2 tc-taprio(8)](https://git.kernel.org/pub/scm/network/iproute2/iproute2.git/tree/man/man8/tc-taprio.8)
3. TAPRIOのコマンド引数型: [iproute2 q_taprio.c](https://git.kernel.org/pub/scm/network/iproute2/iproute2.git/tree/tc/q_taprio.c)
4. TAPRIOのkernel側検証: [Linux kernel sch_taprio.c](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/tree/net/sched/sch_taprio.c)
5. TAPRIOのデータ長補正: [iproute2 tc-stab(8)](https://git.kernel.org/pub/scm/network/iproute2/iproute2.git/tree/man/man8/tc-stab.8)
6. YAML: [YAML Version 1.2.2](https://yaml.org/spec/1.2.2/)
7. JSON Schema: [JSON Schema Draft 7](https://json-schema.org/draft-07)
8. systemdおよびsystemd service unit: [systemd.unit](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html), [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
9. PTPおよび`ptp-wait-ready`コマンドが使用するlinuxptp: [linuxptp ptp4l(8)](https://github.com/richardcochran/linuxptp/blob/master/ptp4l.8)
10. I225-LM: [Intel Ethernet Controller I225-LM](https://www.intel.com/content/www/us/en/products/sku/184676/intel-ethernet-controller-i225-lm/specifications.html)
11. Python: [Python Documentation](https://docs.python.org/3/)
12. AlmaLinux: [AlmaLinux Documentation](https://wiki.almalinux.org/)
13. Ubuntu: [Ubuntu 24.04 LTS Documentation](https://documentation.ubuntu.com/)
14. RPM: [RPM Reference Manual](https://rpm.org/docs/)
15. Debian package: [Debian Policy Manual](https://www.debian.org/doc/debian-policy/)
16. Docker: [Docker Documentation](https://docs.docker.com/)
17. GNU Make: [GNU Make Manual](https://www.gnu.org/software/make/manual/make.html)
18. GNU Bashおよびコマンド補完: [Programmable Completion](https://www.gnu.org/software/bash/manual/html_node/Programmable-Completion.html)
19. bash-completion: [bash-completion project](https://github.com/scop/bash-completion)
20. Z shellおよびコマンド補完: [Zsh Completion System](https://zsh.sourceforge.io/Doc/Release/Completion-System.html)
21. 終了コード: [Bash Reference Manual - Exit Status](https://www.gnu.org/software/bash/manual/html_node/Exit-Status.html)
22. 標準出力および標準エラー出力: [GNU C Library - Standard Streams](https://www.gnu.org/software/libc/manual/html_node/Standard-Streams.html)
23. ログおよびログレベル: [Python logging - Logging Levels](https://docs.python.org/3/library/logging.html#logging-levels)

## 付録A. パッケージ生成手順

### A.1 概要

本プロジェクトでは, RPMパッケージおよびDEBパッケージをDockerコンテナ内で構築します。

RPMパッケージの構築にはAlmaLinux 9を基にしたDocker環境を使用し, DEBパッケージの構築にはUbuntu 24.04を基にしたDocker環境を使用します。

パッケージ構築処理では, ソースをDockerコンテナ内の作業ディレクトリへ複製して処理します。生成したRPMパッケージおよびDEBパッケージは, プロジェクトルートの`dist/`ディレクトリへ出力します。

通常の`make`ではパッケージ生成用のDocker処理を実行しません。

### A.2 前提条件

パッケージを生成する環境では, DockerおよびGNU Makeを使用できることを確認してください。

Dockerイメージを構築する際に, AlmaLinuxおよびUbuntuのパッケージ配布元へアクセスできるネットワーク接続が必要です。

### A.3 RPMパッケージ生成手順

プロジェクトルートで以下を実行します。

```console
./autogen.sh
./configure
make rpm
```

`make rpm`はAlmaLinux 9用のDockerイメージを構築し, Dockerコンテナ内でソース配布アーカイブを生成した後, RPMパッケージを生成します。

正常終了後, 生成されたRPMパッケージが`dist/`配下に存在することを確認してください。

### A.4 DEBパッケージ生成手順

プロジェクトルートで以下を実行します。

```console
./autogen.sh
./configure
make deb
```

`make deb`はUbuntu 24.04用のDockerイメージを構築し, Dockerコンテナ内でDEBパッケージを生成します。

正常終了後, 生成されたDEBパッケージが`dist/`配下に存在することを確認してください。

### A.5 makeターゲット一覧

パッケージ生成に関連する主要なGNU Makeターゲットを以下に示します。

| ターゲット名 | 動作概要 | コマンドラインの例 |
| --- | --- | --- |
| `rpm` | AlmaLinux 9用のDocker環境でRPMパッケージを生成します。 | `make rpm` |
| `deb` | Ubuntu 24.04用のDocker環境でDEBパッケージを生成します。 | `make deb` |
| `dist` | 配布用のソースアーカイブを生成します。 | `make dist` |

`make all`は通常のソース構築を行うターゲットであり, RPMパッケージおよびDEBパッケージの生成は行いません。

### A.6 生成物

RPMパッケージおよびDEBパッケージは以下のディレクトリへ出力します。

```text
dist/
```

生成されるファイル名には`configure.ac`で定義したソフトウェア版数を使用します。

RPMパッケージ生成時は, `configure.ac`の版数とRPM specファイルの版数が一致することを確認します。

DEBパッケージ生成時は, `configure.ac`の版数と`debian/changelog`に記載されたupstream版数が一致することを確認します。

版数が一致しない場合はパッケージ生成を中止します。

### A.7 留意事項

パッケージ生成時は以下に留意してください。

- RPMパッケージ用Docker環境およびDEBパッケージ用Docker環境の構築には外部ネットワークへのアクセスを使用します。
- パッケージ生成処理はDockerコンテナ内の作業ディレクトリで実行します。
- RPMパッケージ生成時は`make dist`で生成したソース配布アーカイブを使用します。
- RPMパッケージとDEBパッケージのソフトウェア版数は`configure.ac`の版数と一致させてください。
- `debian/changelog`にはDEBパッケージの版数と変更内容を記載してください。
- RPM specファイルの`%changelog`にはRPMパッケージの版数と変更内容を記載してください。
- 通常の`make`はDockerを使用したRPMパッケージまたはDEBパッケージの生成を実行しません。