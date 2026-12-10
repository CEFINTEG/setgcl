# setgcl 実機試験仕様書

## 1. 目的

本書は, `setgcl`のRPM/DEBパッケージ, コマンドライン動作, Intel I225-LMへのTAPRIO GCL適用, systemd連携およびBash/Zsh補完を実機で確認するComponent Test(CT)の試験仕様を定義する。

モジュール試験では外部コマンドをモックして設定検証, `tc`引数生成, タイムアウトおよび例外処理を確認する。本CTでは, パッケージとして導入した`setgcl`を実際のOS, systemd, `tc`およびTSN NICと組み合わせて確認する。

## 2. 試験範囲

実機試験では以下を確認する。

- RPM/DEBパッケージのメタデータ, 収録内容, 必須依存関係および弱依存関係。
- パッケージ導入時に`setgcl@.service`が自動的にenable/startされないこと。
- 利用者設定が存在しない状態でパッケージを削除した場合のファイル削除動作。
- 利用者が作成した`/etc/setgcl/setgcl.yaml`をパッケージ削除時に保持すること。
- `setgcl --help`, `setgcl --version`およびCLI書式異常の終了コード。
- Intel I225-LMに対する既定GCLのTAPRIO full-offload適用。
- 1つのインターフェースグループから複数NICへ同一GCLを適用すること。
- `--interface`で1 NICだけを選択して適用すること。
- 全対象NICの事前存在確認を完了するまでGCL適用を開始しないこと。
- 利用者設定異常およびNIC不存在時の終了コード。
- `ptp-wait-ready`正常終了後に`setgcl@<NIC>.service`が起動すること。
- systemd oneshot正常終了後に`active (exited)`となること。
- `setgcl@<NIC>.service`をstopしても適用済みTAPRIOを削除しないこと。
- Bash補完からCLIオプションとNIC候補を取得できること。
- Zsh補完定義の構文が正常であり, 補完関数として読み込み可能であること。

以下はモジュール試験で検証済みであり, 本CTでは故障注入を行わない。

- `tc`コマンドの起動失敗。
- `tc`の0以外の終了状態。
- `tc`タイムアウトと再試行。
- パッケージ資源破損による内部異常。
- 異なるNICデバイスプロファイルを使用する異種NIC構成。

## 3. 試験対象環境

### 3.1 共通条件

実機試験は専用の試験ノードで実行する。CTは対象NICのroot qdiscをTAPRIOへ置換するため, 業務通信中のノードでは実行しない。

共通条件を以下に示す。

| 項目 | 条件 |
| --- | --- |
| 実行権限 | `root` |
| Python | パッケージが要求するPython 3.9以降 |
| TSN NIC | Intel I225-LMを2ポート使用すること |
| 第1 NIC | `tsnnic0` |
| 第2 NIC | `tsnnic1` |
| Traffic Control | `tc`がTAPRIO full-offloadを利用できること |
| PTP準備完了確認 | `ptp-wait-ready`が導入済みであり, 対象環境で正常終了できること |
| Bash補完 | `bash-completion`が導入済みであること |
| Zsh補完 | `zsh`が導入済みであること |

`CT_INTERFACE_PRIMARY`および`CT_INTERFACE_SECONDARY`環境変数を使用してNIC名を変更できる。ただし, 両NICにはIntel I225-LM用標準NICデバイスプロファイルを適用可能であること。

### 3.2 RPM試験環境

RPM試験環境を以下に示す。

| 項目 | 値 |
| --- | --- |
| Linuxディストリビューション | AlmaLinux 9.6 |
| パッケージ形式 | RPM |
| `ptp4l` unit | `ptp4l.service` |
| `ptp-wait-ready` unit | `ptp-wait-ready.service` |
| Zsh補完配置先 | `/usr/share/zsh/site-functions/_setgcl` |

### 3.3 DEB試験環境

DEB試験環境を以下に示す。

| 項目 | 値 |
| --- | --- |
| Linuxディストリビューション | Ubuntu 24.04 |
| パッケージ形式 | DEB |
| `ptp4l` unit | `ptp4l@tsnnic0.service` |
| `ptp-wait-ready` unit | `ptp-wait-ready@tsnnic0.service` |
| Zsh補完配置先 | `/usr/share/zsh/vendor-completions/_setgcl` |

NIC名を変更した場合, DEB環境のinstance unit名も`CT_INTERFACE_PRIMARY`に従って変更する。

### 3.4 CT開始前の状態

一括実行スクリプトを開始する前に以下の状態であること。

- `setgcl`パッケージが導入されていないこと。
- `/etc/setgcl`が存在しないこと。
- `tsnnic0`および`tsnnic1`にTAPRIO root qdiscが設定されていないこと。
- `ptp-wait-ready`の設定およびsystemd unitが実機のPTP構成に合わせて準備済みであること。
- RPMまたはDEBパッケージファイルをCTスクリプトから参照できること。

CTは既存の利用者GCL設定を退避して上書きする処理を行わない。`/etc/setgcl`が存在する場合, 一括実行スクリプトは試験を開始せずFAILとする。

また, 対象NICに既存TAPRIOが存在する場合, 前提条件試験をFAILとする。CT開始前に存在していたqdiscを自動削除する処理は行わない。

## 4. CT設定

### 4.1 設定ファイル構成

CT設定は以下へ分離する。

```text
tests/ct/ct-config.sh
tests/ct/ct-config-common.sh
tests/ct/ct-config-rpm.sh
tests/ct/ct-config-deb.sh
```

`ct-config-common.sh`はRPM/DEBで共通する値を定義する。`ct-config-rpm.sh`と`ct-config-deb.sh`はplatform固有のsystemd unit名およびZsh補完配置先を定義する。

`ct-config.sh`は`CT_PLATFORM`に従ってplatform設定を選択する。実行中のOSから暗黙に判定しない。

| `CT_PLATFORM` | 設定 |
| --- | --- |
| `rpm` | AlmaLinux 9.6向け設定 |
| `deb` | Ubuntu 24.04向け設定 |

### 4.2 共通設定値

主要な共通設定値を以下に示す。

| 変数 | 既定値 | 意味 |
| --- | --- | --- |
| `CT_PACKAGE_NAME` | `setgcl` | パッケージ名 |
| `CT_PACKAGE_VERSION` | `0.1.0` | upstream版数 |
| `CT_RPM_RELEASE` | `1.el9` | RPM Release |
| `CT_DEB_REVISION` | `1` | Debian revision |
| `CT_RPM_PACKAGE_FILE` | `setgcl-0.1.0-1.el9.noarch.rpm` | 試験対象RPMファイル名 |
| `CT_DEB_PACKAGE_FILE` | `setgcl_0.1.0-1_all.deb` | 試験対象DEBファイル名 |
| `CT_PACKAGE_DIR` | `.` | パッケージ配置ディレクトリ |
| `CT_CONFIG_FILE` | `/etc/setgcl/setgcl.yaml` | systemd試験用利用者GCL設定 |
| `CT_INTERFACE_PRIMARY` | `tsnnic0` | 第1試験NIC |
| `CT_INTERFACE_SECONDARY` | `tsnnic1` | 第2試験NIC |
| `CT_INTERFACE_MISSING` | `ctmissing0` | NIC不存在試験で使用する名称 |

パッケージを別ディレクトリへ配置する場合は以下のように指定する。

```bash
sudo env CT_PACKAGE_DIR=/path/to/dist tests/ct/run-ct-rpm.sh
sudo env CT_PACKAGE_DIR=/path/to/dist tests/ct/run-ct-deb.sh
```

## 5. CTスクリプト共通仕様

### 5.1 実装方式

CTはBashスクリプトで実装する。Python, pytestおよびpexpectをCT実行基盤として使用しない。

外部コマンドの成否は終了状態と標準出力/標準エラー出力で判定する。対話入力を必要とするパッケージ操作は行わず, RPMでは`dnf -y`, DEBでは`DEBIAN_FRONTEND=noninteractive apt-get -y`を使用する。

### 5.2 結果表示

個別CTは以下の形式で結果を表示する。

```text
[TEST] CT-FUNC-01 Apply default GCL to one Intel I225-LM interface
[PASS] ...
[RESULT] CT-FUNC-01 PASS
```

一括実行では以下の集計を出力する。

```text
[SUMMARY] PASS=<件数> FAIL=<件数> SKIP=<件数>
[SUITE-RESULT] PASS
```

個別CTはPASSで0, FAILで1を返す。将来, 実機構成上実行不能な試験を明示的にSKIPする場合は77を使用する。

### 5.3 TAPRIO後処理

機能CTおよびsystemd CTは, CT自身が適用したTAPRIO root qdiscを試験終了時に削除する。

```bash
tc qdisc del dev <NIC> root
```

削除対象は, 試験実行中に`qdisc taprio ... root`が確認された対象NICだけとする。

`setgcl`本体が`tc qdisc del`を実行しない仕様と, CT後処理でTAPRIOを削除する操作は別である。

## 6. パッケージCT

### 6.1 CT-PKG-RPM-01 RPMパッケージ収録内容確認

以下を確認する。

- Nameが`setgcl`であること。
- Versionが`0.1.0`であること。
- Releaseが`1.el9`であること。
- Architectureが`noarch`であること。
- `/etc/setgcl`が収録されること。
- `/usr/bin/setgcl`が収録されること。
- `/usr/lib/systemd/system/setgcl@.service`が収録されること。
- Intel I225-LM標準NICデバイスプロファイルが収録されること。
- 利用者設定用およびNICデバイスプロファイル用JSON Schemaが収録されること。
- Bash/Zsh補完定義が収録されること。
- サンプル設定が収録されること。
- `python3`, `python3-pyyaml`, `python3-jsonschema`, `iproute`, `systemd`が必須依存関係であること。
- `bash-completion`, `zsh`がSuggestsであること。

```bash
sudo env CT_PLATFORM=rpm tests/ct/ct-pkg-rpm-01.sh
```

### 6.2 CT-PKG-RPM-02 RPM導入および初期service状態確認

RPMを`dnf install -y`で導入し, 導入版数が`0.1.0-1.el9`であることを確認する。

`setgcl@tsnnic0.service`について以下を確認する。

- `systemctl is-enabled`が`disabled`であること。
- `systemctl is-active`が`inactive`であること。

### 6.3 CT-PKG-RPM-03 RPM削除時の空ディレクトリ削除確認

利用者設定を作成していない状態でRPMを削除し, `/etc/setgcl`, 実行ファイル, systemd unit, profile, completion, 文書が残存しないことを確認する。

### 6.4 CT-PKG-RPM-04 RPM削除時の利用者設定保持確認

RPMを導入後, CT専用の`/etc/setgcl/setgcl.yaml`を作成してRPMを削除する。

以下を確認する。

- `/etc/setgcl`が残ること。
- `/etc/setgcl/setgcl.yaml`が残ること。
- パッケージ管理対象の実行ファイル, systemd unitおよび文書は削除されること。

試験後にCT専用設定ファイルを削除する。

### 6.5 CT-PKG-DEB-01 DEBパッケージ収録内容確認

RPMと同等の収録内容をDEB形式で確認する。以下の差異を使用する。

- Versionは`0.1.0-1`。
- Architectureは`all`。
- Traffic Control依存は`iproute2`。
- Zsh補完は`/usr/share/zsh/vendor-completions/_setgcl`。

### 6.6 CT-PKG-DEB-02 DEB導入および初期service状態確認

`DEBIAN_FRONTEND=noninteractive apt-get install -y`でDEBを導入し, 導入版数および`setgcl@tsnnic0.service`がdisabled/inactiveであることを確認する。

### 6.7 CT-PKG-DEB-03 DEB削除時の空ディレクトリ削除確認

RPMのCT-PKG-RPM-03と同等の確認をDEBで実施する。

### 6.8 CT-PKG-DEB-04 DEB削除時の利用者設定保持確認

RPMのCT-PKG-RPM-04と同等の確認をDEBで実施する。

## 7. 前提条件CT

### 7.1 CT-PREREQUISITE

機能CT開始前に以下を確認する。

- root権限で実行していること。
- `setgcl`, `tc`, `ip`, `systemctl`, `journalctl`, `ptp4l`, `ptp-wait-ready`, `bash`, `zsh`を実行可能であること。
- `bash-completion`のruntime定義を読み込めること。
- Bash/Zsh補完定義, I225-LM profile, systemd template unitおよびサンプル設定が導入済みであること。
- `tsnnic0`, `tsnnic1`が存在し, `ip link show`で参照できること。
- `tsnnic0`, `tsnnic1`にTAPRIO root qdiscが存在しないこと。
- `ctmissing0`というNICが存在しないこと。
- platformに対応する`ptp4l`および`ptp-wait-ready`のsystemd unitが存在すること。
- platformに対応する`ptp4l` unitが`active`であること。
- `/etc/setgcl/setgcl.yaml`が存在しないこと。

## 8. CLIおよびGCL機能CT

### 8.1 CT-CLI-01 CLI基本動作確認

以下を確認する。

- `setgcl --version`が`setgcl 0.1.0`を表示して0で終了すること。
- `setgcl --help`に`--config`, `--interface`, `--verbose`, `--version`, `--help`が表示されること。
- 必須の`--config`を省略した場合にargparseの終了コード2となること。

### 8.2 CT-FUNC-01 1 NICへの既定GCL適用

`tsnnic0`だけを含み, `device_profile`, `taprio`, `execution`を省略した最小設定を作成する。

```yaml
version: 1
interface_groups:
  - name: ct-default
    interfaces:
      - name: tsnnic0
```

以下を実行する。

```bash
setgcl --config <CT設定> --interface tsnnic0
```

終了コード0および`GCL applied successfully: interface=tsnnic0`を確認する。

`tc -d qdisc show dev tsnnic0`で以下に対応するTAPRIO設定を確認する。

```text
handle 100
Traffic Class数 4
flags 0x2
base-time 0
cycle-time 1000000
0x03 / 300000 ns
0x0d / 200000 ns
0x09 / 500000 ns
```

### 8.3 CT-FUNC-02 2 NICへの同一GCL適用

1つのインターフェースグループに`tsnnic0`と`tsnnic1`を記載し, `--interface`を指定せず`setgcl`を実行する。

以下を確認する。

- 終了コード0であること。
- 両NICについて成功メッセージが出力されること。
- 両NICにCT-FUNC-01と同じTAPRIOが設定されること。

### 8.4 CT-FUNC-03 `--interface`選択確認

`tsnnic0`と`tsnnic1`を含む設定に対して以下を実行する。

```bash
setgcl --config <CT設定> --interface tsnnic0
```

以下を確認する。

- `tsnnic0`だけに成功メッセージが出力されること。
- `tsnnic0`にTAPRIOが設定されること。
- `tsnnic1`にはTAPRIOが設定されないこと。

### 8.5 CT-FUNC-04 全NIC事前存在確認

設定ファイルへ`tsnnic0`と存在しない`ctmissing0`をこの順序で記載し, `--interface`を指定せず実行する。

以下を確認する。

- 終了コード11であること。
- `Network interface does not exist: ctmissing0`が出力されること。
- 先に設定へ記載した`tsnnic0`にもTAPRIOが設定されないこと。

これにより, 全対象NICの存在確認が完了してから最初のGCL適用を開始することを確認する。

### 8.6 CT-FUNC-05 利用者設定異常

`version: 2`を指定した設定を使用し, 以下を確認する。

- 終了コード10であること。
- `Configuration error:`が出力されること。
- 対象NICへTAPRIOが設定されないこと。

## 9. systemd連携CT

### 9.1 CT-SYSTEMD-01 PTP準備完了後のGCL適用

`/etc/setgcl/setgcl.yaml`へ`tsnnic0`用の最小設定を作成する。

platformに応じた`ptp-wait-ready` unitを一度inactiveにした後, `setgcl@tsnnic0.service`だけを起動する。これにより`Requires=`および`After=`による依存起動を実際に確認する。

| platform | `ptp-wait-ready` unit |
| --- | --- |
| RPM | `ptp-wait-ready.service` |
| DEB | `ptp-wait-ready@tsnnic0.service` |

以下を確認する。

- `Requires=`に対象`ptp-wait-ready` unitが含まれること。
- `After=`に対象`ptp-wait-ready` unitが含まれること。
- `setgcl@tsnnic0.service`の起動によって`ptp-wait-ready` unitも起動し, `active`となること。
- `ptp-wait-ready`のjournalに`PTP ready:`が記録されること。
- `systemctl is-active setgcl@tsnnic0.service`が`active`であること。
- `SubState`が`exited`であること。
- `tsnnic0`へ既定TAPRIOが適用されること。
- journalに`GCL applied successfully: interface=tsnnic0`が記録されること。

その後`setgcl@tsnnic0.service`をstopし, serviceが`inactive`となってもTAPRIOが残ることを確認する。

試験終了時にCT用TAPRIOと`/etc/setgcl/setgcl.yaml`を削除する。試験開始時に`ptp-wait-ready`がinactiveであった場合はinactiveへ戻し, activeであった場合はactiveの状態を維持する。

## 10. completion CT

### 10.1 CT-COMPLETION-BASH-01 Bash補完

導入済み`bash-completion`と`/usr/share/bash-completion/completions/setgcl`を読み込み, 補完関数を直接実行する。

以下を確認する。

- `setgcl --inter`に対して`--interface`が候補になること。
- `setgcl --interface <TAB>`相当の呼出しで`tsnnic0`, `tsnnic1`が候補になること。
- `--interface=<value>`形式でもNIC候補を取得できること。

端末への実TAB入力は試験条件にしない。

### 10.2 CT-COMPLETION-ZSH-01 Zsh補完

以下を確認する。

- platform固有の配置先に`_setgcl`が存在すること。
- `zsh -n`による構文検証が成功すること。
- Zshの`fpath`へ配置ディレクトリを追加し, `_setgcl`を補完関数としてautoload可能であること。
- 補完定義に`--config`, `--interface`, `--verbose`, `--version`が含まれること。

Zshの候補生成ロジック自体はモジュール試験でも検証し, 実機CTではOSパッケージとしての配置および読み込みを確認する。

## 11. 一括実行

### 11.1 RPM

試験対象RPMをカレントディレクトリへ配置して以下を実行する。

```bash
sudo tests/ct/run-ct-rpm.sh
```

別ディレクトリの場合は以下とする。

```bash
sudo env CT_PACKAGE_DIR=/path/to/dist tests/ct/run-ct-rpm.sh
```

### 11.2 DEB

試験対象DEBをカレントディレクトリへ配置して以下を実行する。

```bash
sudo tests/ct/run-ct-deb.sh
```

別ディレクトリの場合は以下とする。

```bash
sudo env CT_PACKAGE_DIR=/path/to/dist tests/ct/run-ct-deb.sh
```

### 11.3 実行順序

一括実行では以下の順序で試験する。

1. パッケージ収録内容確認。
2. パッケージ導入と初期service状態確認。
3. 利用者設定がない場合のパッケージ削除確認。
4. 利用者設定を保持するパッケージ削除確認。
5. 機能試験用にパッケージを再導入。
6. 実機前提条件確認。前提条件がFAILの場合は以降の機能CTを開始しない。
7. CLI基本動作確認。
8. GCL機能CT。
9. systemd連携CT。
10. Bash/Zsh completion CT。

パッケージCT後に再導入した`setgcl`パッケージは, 試験結果確認のため一括CT終了後も導入状態を維持する。不要な場合は試験結果確認後に利用者が削除する。

## 12. 試験後確認

一括CT正常終了後, 以下を確認する。

- `tsnnic0`, `tsnnic1`にCTが適用したTAPRIOが残存していないこと。
- `/etc/setgcl/setgcl.yaml`がCTによって残存していないこと。
- `setgcl`パッケージは機能試験用に導入された状態であること。
- `ptp4l`および`ptp-wait-ready`の状態はCT開始前の運用方針に従って確認すること。

CT中の異常終了時にはtrapでCTが適用したTAPRIOおよび一時設定の後処理を試行する。後処理失敗時は`[WARN]`を出力するため, 手動で状態を確認する。
