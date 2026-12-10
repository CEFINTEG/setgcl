# setgcl 構成設計書

本稿は, `setgcl`がLinux Traffic Controlを使用してTime-Sensitive Networking (TSN)対応Network Interface Card (NIC)へGate Control List (GCL)を設定するためのソフトウェアについて, モジュール構成, モジュール間の処理シーケンス, データフロー, 各モジュールの責務および実装方針を規定する構成設計書である。

本稿では, 「利用者GCL設定の読み込み」, 「NICデバイスプロファイルの読み込み」, 「設定内容の検証」, 「GCL設定値の生成」, 「GCLの適用」, 「タイムアウトと再試行」および「systemdからの実行」を構成設計上の操作単位として扱う。

## 版数履歴

| 版数 | 日付 | 更新者 | 概要 |
| --- | --- | --- | --- |
| 0.1 | 2026/09/07 | 加藤 | ドラフト版作成 |

## 目次

- [setgcl 構成設計書](#setgcl-構成設計書)
  - [版数履歴](#版数履歴)
  - [目次](#目次)
  - [モジュール構成](#モジュール構成)
    - [モジュール一覧](#モジュール一覧)
    - [関連データファイル](#関連データファイル)
    - [モジュール依存関係](#モジュール依存関係)
    - [モジュール間の処理シーケンス](#モジュール間の処理シーケンス)
      - [利用者GCL設定の読み込み操作処理シーケンス](#利用者gcl設定の読み込み操作処理シーケンス)
      - [利用者GCL設定の読み込み操作データフロー](#利用者gcl設定の読み込み操作データフロー)
      - [利用者GCL設定の読み込み操作動作概要](#利用者gcl設定の読み込み操作動作概要)
      - [NICデバイスプロファイルの読み込み操作処理シーケンス](#nicデバイスプロファイルの読み込み操作処理シーケンス)
      - [NICデバイスプロファイルの読み込み操作データフロー](#nicデバイスプロファイルの読み込み操作データフロー)
      - [NICデバイスプロファイルの読み込み操作動作概要](#nicデバイスプロファイルの読み込み操作動作概要)
      - [設定内容の検証操作処理シーケンス](#設定内容の検証操作処理シーケンス)
      - [設定内容の検証操作データフロー](#設定内容の検証操作データフロー)
      - [設定内容の検証操作動作概要](#設定内容の検証操作動作概要)
      - [GCL設定値の生成操作処理シーケンス](#gcl設定値の生成操作処理シーケンス)
      - [GCL設定値の生成操作データフロー](#gcl設定値の生成操作データフロー)
      - [GCL設定値の生成操作動作概要](#gcl設定値の生成操作動作概要)
      - [GCLの適用操作処理シーケンス](#gclの適用操作処理シーケンス)
      - [GCLの適用操作データフロー](#gclの適用操作データフロー)
      - [GCLの適用操作動作概要](#gclの適用操作動作概要)
      - [タイムアウトと再試行操作処理シーケンス](#タイムアウトと再試行操作処理シーケンス)
      - [タイムアウトと再試行操作データフロー](#タイムアウトと再試行操作データフロー)
      - [タイムアウトと再試行操作動作概要](#タイムアウトと再試行操作動作概要)
      - [systemdからの実行操作処理シーケンス](#systemdからの実行操作処理シーケンス)
      - [systemdからの実行操作データフロー](#systemdからの実行操作データフロー)
      - [systemdからの実行操作動作概要](#systemdからの実行操作動作概要)
      - [コマンド補完操作処理シーケンス](#コマンド補完操作処理シーケンス)
      - [コマンド補完操作データフロー](#コマンド補完操作データフロー)
      - [コマンド補完操作動作概要](#コマンド補完操作動作概要)
    - [各モジュールの責務, 提供機能](#各モジュールの責務-提供機能)
      - [`model.py`モジュールの責務](#modelpyモジュールの責務)
      - [`model.py`モジュールの提供機能](#modelpyモジュールの提供機能)
        - [データクラス一覧](#データクラス一覧)
        - [データクラス構成図](#データクラス構成図)
        - [`ScheduleConfig`](#scheduleconfig)
        - [`TaprioUserConfig`](#tapriouserconfig)
        - [`ExecutionConfig`](#executionconfig)
        - [`InterfaceConfig`](#interfaceconfig)
        - [`InterfaceGroupConfig`](#interfacegroupconfig)
        - [`UserConfig`](#userconfig)
        - [`DeviceIdentity`](#deviceidentity)
        - [`QueueConfig`](#queueconfig)
        - [`TaprioDeviceProfile`](#tapriodeviceprofile)
        - [`StabProfile`](#stabprofile)
        - [`DeviceProfile`](#deviceprofile)
        - [`ResolvedScheduleEntry`](#resolvedscheduleentry)
        - [`ResolvedTaprioConfig`](#resolvedtaprioconfig)
        - [`ResolvedConfig`](#resolvedconfig)
      - [`configuration.py`モジュールの責務](#configurationpyモジュールの責務)
      - [`configuration.py`モジュールの提供機能](#configurationpyモジュールの提供機能)
        - [補助データクラス](#補助データクラス)
        - [例外](#例外)
        - [公開関数一覧](#公開関数一覧)
        - [利用者GCL設定の既定値](#利用者gcl設定の既定値)
        - [利用者GCL設定の意味検証](#利用者gcl設定の意味検証)
        - [NICデバイスプロファイルの意味検証](#nicデバイスプロファイルの意味検証)
        - [利用者GCL設定とNICデバイスプロファイルの相関検証](#利用者gcl設定とnicデバイスプロファイルの相関検証)
      - [`cli.py`モジュールの責務](#clipyモジュールの責務)
      - [`cli.py`モジュールの提供機能](#clipyモジュールの提供機能)
      - [`setgcl.py`モジュールの責務](#setgclpyモジュールの責務)
      - [`core_i18n.py`モジュールの責務](#core_i18npyモジュールの責務)
      - [`_config.py`モジュールの責務](#_configpyモジュールの責務)
      - [`__init__.py`モジュールの責務](#__init__pyモジュールの責務)
  - [データモデル](#データモデル)
    - [全体データフロー](#全体データフロー)
    - [利用者GCL設定から`UserConfig`への対応](#利用者gcl設定からuserconfigへの対応)
    - [NICデバイスプロファイルから`DeviceProfile`への対応](#nicデバイスプロファイルからdeviceprofileへの対応)
    - [`ResolvedConfig`の生成規則](#resolvedconfigの生成規則)
  - [設定処理方式](#設定処理方式)
    - [YAML読込と位置情報保持](#yaml読込と位置情報保持)
    - [YAML文書の受入条件](#yaml文書の受入条件)
    - [JSON Schema検証](#json-schema検証)
    - [既定値統合](#既定値統合)
    - [設定処理と実行処理の境界](#設定処理と実行処理の境界)
  - [例外設計](#例外設計)
    - [設定系例外](#設定系例外)
    - [実行系異常](#実行系異常)
  - [実装上の共通方針](#実装上の共通方針)
  - [確定済み設計事項](#確定済み設計事項)

## モジュール構成

### モジュール一覧

本ソフトウェアは以下のPythonモジュールから構成される。

| モジュール名 | パス | 提供機能 |
| --- | --- | --- |
| `__init__.py` | `src/setgcl/__init__.py` | `setgcl`パッケージを定義する。 |
| `_config.py` | `src/setgcl/_config.py` | configure処理で生成されたパッケージ版数, 設定ファイル配置先および共有データ配置先を提供する。 |
| `cli.py` | `src/setgcl/cli.py` | コマンドライン引数を解析し, 設定読込, `--interface`による対象NIC選択, GCL適用処理を順番に呼び出す。 |
| `configuration.py` | `src/setgcl/configuration.py` | YAML読込, JSON Schema検証, インターフェースグループ単位の既定値適用, NICごとのprofile解決, 意味・相関検証および複数の`ResolvedConfig`生成を行う。 |
| `model.py` | `src/setgcl/model.py` | 検証後にプログラム内部で使用する不変データモデルを定義する。 |
| `setgcl.py` | `src/setgcl/setgcl.py` | 対象NICの存在確認, `tc`コマンド引数生成, `tc qdisc replace`実行, タイムアウトおよび再試行制御を行う。 |
| `core_i18n.py` | `src/setgcl/core_i18n.py` | 利用者向けメッセージの翻訳処理を提供する。 |

`_config.py`はソースファイル`src/setgcl/_config.py.in`からconfigure処理によって生成する。実装コードから設定ディレクトリや共有データディレクトリを直接記述せず, `_config.py`が提供する値を使用する。

### 関連データファイル

Pythonモジュール以外に, 以下のデータファイルを使用する構成とする。

| 種別 | 配置先 | 用途 |
| --- | --- | --- |
| 利用者GCL設定Schema | `src/setgcl/schema/setgcl-config.schema.json` | 利用者GCL設定の構造, 型, 必須項目および未定義項目を検証する。 |
| NICデバイスプロファイルSchema | `src/setgcl/schema/device-profile.schema.json` | NICデバイスプロファイルの構造, 型, 必須項目および未定義項目を検証する。 |
| 標準NICデバイスプロファイル | `src/setgcl/device_profiles/intel-i225-lm.yaml` | I225-LM固有のTAPRIO設定値を保持する。 |
| Bash補完スクリプト | `compl/setgcl` | `setgcl`のコマンドラインオプション, YAMLファイルおよびNIC名のBash補完候補を生成する。 |
| Zsh補完スクリプト | `compl/_setgcl` | `setgcl`のコマンドラインオプション, YAMLファイルおよびNIC名のZsh補完候補を生成する。 |

インストール後の標準NICデバイスプロファイルは`${DATADIR}/setgcl/device-profiles/`配下へ配置し, `configuration.py`は`_config.py`の`DATADIR`を基に参照する。

### モジュール依存関係

モジュール間の依存方向を以下に示す。

```mermaid
flowchart TD
    CLI["cli.py"] --> CONF["configuration.py"]
    CLI --> ENGINE["setgcl.py"]
    CLI --> I18N["core_i18n.py"]
    CLI --> CFG["_config.py"]

    CONF --> MODEL["model.py"]
    CONF --> CFG
    CONF --> YAML["PyYAML"]
    CONF --> SCHEMA["jsonschema"]

    ENGINE --> MODEL
    ENGINE --> PROC["subprocess"]

    I18N --> GETTEXT["gettext"]
```

依存方向は上位モジュールから下位モジュールへの一方向とし, `model.py`から`configuration.py`, `setgcl.py`または`cli.py`を参照しない。`configuration.py`は1つの利用者GCL設定から対象NICごとの`ResolvedConfig`を生成し, `setgcl.py`は設定ファイルを直接読み込まず個々の`ResolvedConfig`だけを入力とする。

### モジュール間の処理シーケンス

各外部機能操作時に実行されるモジュール間の処理の流れを説明する。本節ではMermaidのsequence diagramを用いてモジュール間の呼出関係を示し, flowchartを用いて各操作のデータフローを示す。

#### 利用者GCL設定の読み込み操作処理シーケンス

```mermaid
sequenceDiagram
    actor User as 利用者
    participant CLI as cli.py
    participant CONF as configuration.py
    participant FS as ファイルシステム
    participant YAML as PyYAML
    participant JS as jsonschema
    participant MODEL as model.py

    User->>CLI: --config FILE [--interface NIC]
    CLI->>CONF: load_and_validate_user_configuration(FILE)
    CONF->>FS: YAMLファイル読込
    FS-->>CONF: UTF-8テキスト
    CONF->>YAML: 値とYAMLノードを解析
    YAML-->>CONF: Mapping + 位置情報
    CONF->>CONF: load_user_configuration_schema()
    CONF->>JS: Draft 7 Schema検証
    JS-->>CONF: 検証結果
    CONF->>CONF: インターフェースグループごとに既定値統合・意味検証
    CONF->>MODEL: InterfaceConfig / InterfaceGroupConfig / UserConfig生成
    MODEL-->>CONF: UserConfig
    CONF-->>CLI: UserConfig
```

#### 利用者GCL設定の読み込み操作データフロー

```mermaid
flowchart LR
    A["利用者GCL YAML"] --> B["ConfigurationDocument"]
    B --> C["Schema検証済み Mapping"]
    C --> D["グループごとの既定値統合"]
    D --> E["意味検証"]
    E --> F["InterfaceConfig"]
    F --> G["InterfaceGroupConfig"]
    G --> H["UserConfig"]
```

#### 利用者GCL設定の読み込み操作動作概要

1. `cli.py`は`--config`で指定されたファイルパスを`configuration.py`へ渡す。`--interface`は対象NIC選択に使用し, YAML読込処理そのものには影響させない。
2. `configuration.py`はUTF-8でYAMLファイルを読み込み, 値とYAMLノード位置情報を取得する。
3. 空のYAML文書, 複数YAML文書およびroot要素がmapping以外のYAML文書を設定エラーとして扱う。
4. YAML上のキーおよび値の位置を`ConfigurationDocument.locations`へ記録し, 後続のSchemaエラーで行番号と列番号を報告できるようにする。
5. JSON Schema Draft 7による構造検証に成功した設定だけを既定値統合処理へ渡す。
6. `version`, `interface_groups`, 各グループの`name`, `interfaces`および各NICの`name`には既定値を与えず, 利用者による指定を必須とする。
7. `taprio`および`execution`の省略可能項目はインターフェースグループごとに組み込み既定値と統合する。
8. 各NICの`device_profile`と`device_profile_file`を保持した`InterfaceConfig`, 共有GCLと実行条件を保持した`InterfaceGroupConfig`, それらを保持する`UserConfig`へ変換する。

#### NICデバイスプロファイルの読み込み操作処理シーケンス

```mermaid
sequenceDiagram
    participant CONF as configuration.py
    participant CFG as _config.py
    participant FS as ファイルシステム
    participant YAML as PyYAML
    participant JS as jsonschema
    participant MODEL as model.py

    loop 対象InterfaceConfigごと
        alt device_profile_file指定
            CONF->>FS: 指定profileファイル読込
        else device_profile指定または両方省略
            CONF->>CFG: DATADIR参照
            CFG-->>CONF: 共有データ配置先
            CONF->>CONF: 標準profile名を解決
            CONF->>FS: 標準profile読込
        end
        FS-->>CONF: YAMLテキスト
        CONF->>YAML: YAML解析
        YAML-->>CONF: Mapping
        CONF->>JS: device-profile.schema.jsonで検証
        JS-->>CONF: 検証結果
        CONF->>CONF: profile意味検証
        CONF->>MODEL: DeviceProfile生成
        MODEL-->>CONF: DeviceProfile
    end
```

#### NICデバイスプロファイルの読み込み操作データフロー

```mermaid
flowchart LR
    I["InterfaceConfig"] --> A{"profile指定方法"}
    A -->|device_profile| B["標準profile名"]
    A -->|device_profile_file| C["profileファイルパス"]
    A -->|両方省略| D["intel-i225-lm"]
    B --> E["NICデバイスプロファイル YAML"]
    C --> E
    D --> E
    E --> F["Schema検証済み Mapping"]
    F --> G["意味検証"]
    G --> H["DeviceProfile"]
```

#### NICデバイスプロファイルの読み込み操作動作概要

1. NICデバイスプロファイルの選択情報はCLIではなく各`InterfaceConfig`が保持する。
2. `device_profile`と`device_profile_file`は同一NICで相互排他とする。
3. 両方を省略した場合は標準profile名`intel-i225-lm`を使用する。
4. 標準profile名はプログラム内部の対応表からファイル名へ変換し, 利用者入力を直接ファイルパスへ連結しない。
5. 標準profileはパッケージが提供する資源として扱い, 読込失敗または内容不正を`DeviceProfileResourceError`として扱う。
6. `device_profile_file`で指定されたprofileは利用者設定として扱い, 読込失敗または内容不正を`ConfigurationError`として扱う。
7. NICデバイスプロファイルには既定値を補完せず, 必要項目が全て記載された完全なNIC定義であることを要求する。
8. 対象NICごとにSchema検証と意味検証を行い, `DeviceProfile`へ変換する。

#### 設定内容の検証操作処理シーケンス

```mermaid
sequenceDiagram
    participant CLI as cli.py
    participant CONF as configuration.py
    participant MODEL as model.py
    participant ENGINE as setgcl.py
    participant OS as Linux OS

    CLI->>CONF: create_user_config(file_settings)
    CONF->>MODEL: UserConfig生成
    MODEL-->>CONF: UserConfig
    CLI->>CONF: select_interface_configs(UserConfig, interface_name)
    CONF-->>CLI: 対象InterfaceConfig一覧
    loop 対象NICごと
        CLI->>CONF: resolve_device_profile(InterfaceConfig)
        CONF-->>CLI: DeviceProfile
        CLI->>CONF: create_resolved_config(InterfaceGroupConfig, InterfaceConfig, DeviceProfile)
        CONF->>CONF: validate_configuration_compatibility()
        CONF->>MODEL: ResolvedConfig生成
        MODEL-->>CONF: ResolvedConfig
    end
    loop 全ResolvedConfig
        CLI->>ENGINE: 対象NIC存在確認要求
        ENGINE->>OS: NIC存在確認
        OS-->>ENGINE: 確認結果
        ENGINE-->>CLI: 確認結果
    end
```

#### 設定内容の検証操作データフロー

```mermaid
flowchart TD
    UY["利用者GCL設定"] --> US["Schema検証"]
    US --> UM["グループ/NIC意味検証"]
    UM --> U["UserConfig"]
    U --> SEL["対象NIC選択"]
    SEL --> I["InterfaceGroupConfig + InterfaceConfig"]
    I --> P["NICごとのDeviceProfile解決"]
    P --> CV["GCLとprofileの相関検証"]
    CV --> R["NICごとのResolvedConfig"]
    R --> N["全対象NIC存在確認"]
    N --> READY["適用開始可能"]
```

#### 設定内容の検証操作動作概要

設定検証は以下の段階で実施する。

1. JSON Schema検証では, データ型, 必須項目, 配列およびmapping構造, 未定義項目の禁止など, 単独の設定ファイルから判断可能な構造条件を検証する。
2. 利用者設定の意味検証では, インターフェースグループ名の重複, NIC名の全グループ横断重複, `device_profile`と`device_profile_file`の同時指定, GCL値域などを検証する。
3. NICデバイスプロファイルの意味検証では, 値の範囲, queue構成などを検証する。
4. 相関検証では, インターフェースグループのGCLと各NICのNICデバイスプロファイルを組み合わせた場合にのみ判定可能な条件をNICごとに検証する。代表例は`open_traffic_classes`の各Traffic Class番号が対象NICの`num_tc`未満であることである。
5. `--interface`指定時は利用者GCL設定内に指定NICが1件存在することを確認し, 当該NICだけを対象とする。
6. 複数NICを対象とする場合も, 全対象NICについて`ResolvedConfig`生成とNIC存在確認が完了するまで`tc`コマンドを実行しない。

事前検証エラーを1件でも検出した場合はGCL適用処理へ進まない。

#### GCL設定値の生成操作処理シーケンス

```mermaid
sequenceDiagram
    participant CONF as configuration.py
    participant MODEL as model.py

    loop 対象InterfaceConfigごと
        CONF->>CONF: create_resolved_config(InterfaceGroupConfig, InterfaceConfig, DeviceProfile)
        CONF->>CONF: validate_configuration_compatibility()
        loop ScheduleConfigごと
            CONF->>CONF: gate mask算出
            CONF->>MODEL: ResolvedScheduleEntry生成
        end
        CONF->>CONF: cycle-time算出
        CONF->>MODEL: ResolvedTaprioConfig生成
        CONF->>MODEL: ResolvedConfig生成
        MODEL-->>CONF: ResolvedConfig
    end
```

#### GCL設定値の生成操作データフロー

```mermaid
flowchart LR
    G["InterfaceGroupConfig.taprio"] --> S["ScheduleConfig"]
    S --> M["gate mask算出"]
    S --> C["cycle-time合計"]
    M --> RS["ResolvedScheduleEntry"]
    I["InterfaceConfig.name"] --> R["ResolvedConfig"]
    D["NICごとのDeviceProfile"] --> RT["ResolvedTaprioConfig"]
    RS --> RT
    C --> RT
    RT --> R
```

#### GCL設定値の生成操作動作概要

1. 同一インターフェースグループに属するNICでは同じ`TaprioUserConfig`と`ExecutionConfig`を使用する。
2. NICデバイスプロファイルはNICごとに解決し, `ResolvedConfig`は1 NICにつき1個生成する。
3. gate maskは各Traffic Class番号`n`について`2 ** n`を算出し, その合計値として生成する。
4. `open_traffic_classes`が空の場合は合計値を0とし, 全Traffic Classのgateが閉じた状態を表す。
5. cycle-timeは全`ScheduleConfig.interval_ns`の合計値として生成する。
6. `ResolvedConfig`生成後の処理では, 元のYAML辞書, 既定値, インターフェースグループ構造またはprofile選択方法を参照しない。

#### GCLの適用操作処理シーケンス

```mermaid
sequenceDiagram
    actor User as 利用者
    participant CLI as cli.py
    participant CONF as configuration.py
    participant ENGINE as setgcl.py
    participant TC as tcコマンド

    User->>CLI: setgcl --config FILE [--interface NIC]
    CLI->>CONF: 全対象NICのResolvedConfig生成
    CONF-->>CLI: Tuple[ResolvedConfig, ...]
    loop ResolvedConfigを記載順に処理
        CLI->>ENGINE: GCL適用要求
        ENGINE->>ENGINE: tc argv生成
        ENGINE->>TC: tc qdisc replaceをargv形式で実行
        TC-->>ENGINE: 終了状態, stdout, stderr
        alt 成功
            ENGINE-->>CLI: 適用成功
        else 異常
            ENGINE-->>CLI: 適用異常
            CLI-->>User: 後続NICへ進まず異常終了
        end
    end
    CLI-->>User: 全対象NIC成功
```

#### GCLの適用操作データフロー

```mermaid
flowchart LR
    A["Tuple[ResolvedConfig, ...]"] --> B["記載順で1件選択"]
    B --> C["tc argv: sequence of str"]
    C --> D["subprocess.run"]
    D --> E{"tc終了状態"}
    E -->|0| F["次のResolvedConfig"]
    E -->|非0/異常| G["後続処理停止"]
    F --> B
```

#### GCLの適用操作動作概要

1. 事前検証済みの`ResolvedConfig`を1 NIC単位で`setgcl.py`へ渡す。
2. `--interface`未指定時は利用者GCL設定のインターフェースグループ順と各グループ内のNIC記載順で処理する。`--interface`指定時は対象が1件となる。
3. `setgcl.py`は`ResolvedConfig`から`tc qdisc replace`へ渡す引数列を生成する。
4. `tc`コマンドはshellを介さず, `subprocess.run()`へ引数列として渡す。
5. `tc qdisc del`は実行せず, `tc qdisc replace`だけを使用する。
6. `tc`の終了状態が0の場合だけ当該NICのGCL適用成功として扱う。
7. 0以外の終了状態または再試行不能な異常では後続NICへの適用を中止する。
8. 既に成功したNICの設定をrollbackしない。
9. `tc`の標準出力および標準エラー出力は異常原因を報告できるよう保持する。

#### タイムアウトと再試行操作処理シーケンス

```mermaid
sequenceDiagram
    participant ENGINE as setgcl.py
    participant TC as tcコマンド
    participant TIMER as time

    loop attempt = 1..max_attempts
        ENGINE->>TC: subprocess.run(argv, timeout=command_timeout_seconds)
        alt 終了状態 = 0
            TC-->>ENGINE: 成功
            ENGINE-->>ENGINE: 処理終了
        else 終了状態 != 0
            TC-->>ENGINE: CompletedProcess
            ENGINE-->>ENGINE: 再試行せず異常終了
        else TimeoutExpired
            TC-->>ENGINE: TimeoutExpired
            alt attempt < max_attempts
                ENGINE->>TIMER: retry_interval_seconds待機
                TIMER-->>ENGINE: 待機完了
            else attempt = max_attempts
                ENGINE-->>ENGINE: タイムアウト異常終了
            end
        end
    end
```

#### タイムアウトと再試行操作データフロー

```mermaid
flowchart TD
    A["ExecutionConfig"] --> B["command_timeout_seconds"]
    A --> C["max_attempts"]
    A --> D["retry_interval_seconds"]
    B --> E["subprocess.run timeout"]
    C --> F["試行回数制御"]
    D --> G["再試行待機"]
    E --> H{"実行結果"}
    H -->|成功| I["正常終了"]
    H -->|非0終了| J["即時異常"]
    H -->|TimeoutExpired| F
    F -->|再試行可能| G
    G --> E
    F -->|上限到達| K["タイムアウト異常"]
```

#### タイムアウトと再試行操作動作概要

1. `execution.command_timeout_seconds`を`subprocess.run()`のtimeoutへ指定する。
2. `execution.max_attempts`は初回実行を含む総試行回数として使用する。
3. `subprocess.TimeoutExpired`を一時的な実行失敗として扱い, 最大試行回数へ到達するまで再試行する。
4. 再試行前は`execution.retry_interval_seconds`だけ待機する。
5. `tc`が実行を完了して0以外の終了状態を返した場合は入力または実行環境の異常として扱い, stderrの文字列による分類を行わず再試行しない。
6. 再試行待機中に終了要求を受けた場合は次の試行を開始しない。

#### systemdからの実行操作処理シーケンス

```mermaid
sequenceDiagram
    participant SYSTEMD as systemd
    participant WAIT as ptp-wait-ready
    participant UNIT as setgcl@.service
    participant CLI as cli.py
    participant CONF as configuration.py
    participant ENGINE as setgcl.py

    SYSTEMD->>WAIT: PTP準備完了待機
    WAIT-->>SYSTEMD: 正常終了
    SYSTEMD->>UNIT: setgcl@NIC.serviceを起動
    UNIT->>CLI: setgcl --config /etc/setgcl/setgcl.yaml --interface NIC
    CLI->>CONF: 共通設定読込・NIC選択・ResolvedConfig生成
    CONF-->>CLI: 対象NICのResolvedConfig
    CLI->>ENGINE: GCL適用要求
    ENGINE-->>CLI: 適用結果
    CLI-->>UNIT: 終了状態
```

#### systemdからの実行操作データフロー

```mermaid
flowchart LR
    A["systemd instance名 NIC"] --> B["--interface NIC"]
    C["/etc/setgcl/setgcl.yaml"] --> D["UserConfig"]
    B --> E["対象InterfaceConfig選択"]
    D --> E
    E --> F["DeviceProfile解決"]
    F --> G["ResolvedConfig"]
    G --> H["tc qdisc replace"]
```

#### systemdからの実行操作動作概要

1. systemd service unit間の依存関係によって, 対象NICに対応する`ptp-wait-ready`の正常終了後に`setgcl@<NIC>.service`を起動する。
2. systemdのinstance名はNIC名とし, インターフェースグループ名はinstance名に使用しない。
3. 全NICが共通して参照する`/etc/setgcl/setgcl.yaml`を`--config`へ指定する。
4. `%I`で得たinstance名を`--interface`へ指定し, 共通設定から対象NICだけを選択する。
5. direct CLI実行とsystemd実行で設定解決およびGCL適用処理を分岐させず, `cli.py`から同じ処理を使用する。
6. `setgcl@.service`は`Type=oneshot`および`RemainAfterExit=yes`とし, 正常終了後に`active (exited)`を維持する。


#### コマンド補完操作処理シーケンス

```mermaid
sequenceDiagram
    actor User as 利用者
    participant SHELL as Bash / Zsh
    participant COMP as 補完スクリプト
    participant FS as ファイルシステム

    User->>SHELL: setgclの入力途中で補完要求
    SHELL->>COMP: 現在の引数列を渡す
    alt オプション名
        COMP-->>SHELL: 確定済みCLIオプション候補
    else --configの値
        COMP->>FS: YAMLファイル候補を取得
        FS-->>COMP: ファイル候補
        COMP-->>SHELL: 設定ファイル候補
    else --interfaceの値
        COMP->>FS: /sys/class/netを参照
        FS-->>COMP: NIC名
        COMP-->>SHELL: NIC候補
    end
    SHELL-->>User: 補完候補を表示または入力
```

#### コマンド補完操作データフロー

```mermaid
flowchart LR
    A["現在のコマンドライン"] --> B["Bash / Zsh補完スクリプト"]
    C["*.yaml / *.yml"] --> B
    D["/sys/class/net/*"] --> B
    B --> E["補完候補"]
```

#### コマンド補完操作動作概要

1. Bash用`compl/setgcl`とZsh用`compl/_setgcl`はPythonモジュールから独立した補助ファイルとして実装する。
2. オプション名は`cli.py`で確定している`--config`, `--interface`, `--verbose`, `--version`, `-h`および`--help`を候補とする。
3. `--config`の値はYAMLファイルを候補とし, Bashでは`bash-completion`の`_filedir`を利用可能な場合に使用する。`_filedir`を利用できない場合はBash標準のファイル候補へ切り替える。
4. `--interface`の値は実行ノードの`/sys/class/net`に存在するNIC名を候補とする。
5. 補完処理では利用者GCL設定を解析しない。設定ファイル解析をshell側へ重複実装せず, NICが利用者GCL設定に含まれることの検証は`configuration.py`へ一元化する。
6. `--config FILE`と`--config=FILE`, `--interface NIC`と`--interface=NIC`の両形式を補完対象とする。
7. RPMではBash補完を`${datarootdir}/bash-completion/completions/setgcl`, Zsh補完を`${datarootdir}/zsh/site-functions/_setgcl`へ導入する。DEBではZshの配布パッケージ向け配置先として`/usr/share/zsh/vendor-completions/_setgcl`を使用する。

### 各モジュールの責務, 提供機能

#### `model.py`モジュールの責務

`model.py`は, 検証済みの設定内容をプログラム内部で保持するための不変データモデルを規定する。

設定ファイルの読込位置, YAMLノード情報, JSON Schema情報およびCLI解析結果は`model.py`へ保持しない。これらは設定読込処理またはCLI処理固有の情報であり, 実行時データモデルと分離する。

`model.py`で定義するデータクラスは全て`@dataclasses.dataclass(frozen=True)`を使用する。配列値は変更可能な`list`ではなく`Tuple`を保持し, 検証済み設定が後続処理で変更されることを防止する。

#### `model.py`モジュールの提供機能

##### データクラス一覧

`model.py`に以下の12データクラスを定義する。

| データクラス | 用途 |
| --- | --- |
| `ScheduleConfig` | 利用者GCLの1時間区間を保持する。 |
| `TaprioUserConfig` | 利用者が指定するTAPRIO設定を保持する。 |
| `ExecutionConfig` | `tc`コマンドのタイムアウトおよび再試行条件を保持する。 |
| `UserConfig` | 利用者GCL設定全体を保持する。 |
| `DeviceIdentity` | NICデバイスプロファイルの識別情報を保持する。 |
| `QueueConfig` | 1つの送信queue割当てを保持する。 |
| `TaprioDeviceProfile` | NIC固有のTAPRIO設定を保持する。 |
| `StabProfile` | NIC固有の`stab`設定を保持する。 |
| `DeviceProfile` | NICデバイスプロファイル全体を保持する。 |
| `ResolvedScheduleEntry` | gate mask算出済みのGCLエントリを保持する。 |
| `ResolvedTaprioConfig` | 利用者設定とNICデバイスプロファイルを統合したTAPRIO設定を保持する。 |
| `ResolvedConfig` | `setgcl.py`へ渡す最終実行設定を保持する。 |

##### データクラス構成図

```mermaid
classDiagram
    class ScheduleConfig {
        +Tuple open_traffic_classes
        +int interval_ns
    }

    class TaprioUserConfig {
        +int base_time_ns
        +Tuple schedule
    }

    class ExecutionConfig {
        +float command_timeout_seconds
        +int max_attempts
        +float retry_interval_seconds
    }

    class InterfaceConfig {
        +str name
        +Optional[str] device_profile
        +Optional[str] device_profile_file
    }
    class InterfaceGroupConfig {
        +str name
        +Tuple~InterfaceConfig~ interfaces
        +TaprioUserConfig taprio
        +ExecutionConfig execution
    }
    class UserConfig {
        +int version
        +Tuple~InterfaceGroupConfig~ interface_groups
    }

    class DeviceIdentity {
        +str name
        +str vendor
        +str model
    }

    class QueueConfig {
        +int count
        +int offset
    }

    class TaprioDeviceProfile {
        +int num_tc
        +Tuple priority_map
        +Tuple queues
        +int flags
    }

    class StabProfile {
        +int mtu
        +int tsize
        +int overhead
        +str linklayer
    }

    class DeviceProfile {
        +int version
        +DeviceIdentity device
        +TaprioDeviceProfile taprio
        +StabProfile stab
    }

    class ResolvedScheduleEntry {
        +Tuple open_traffic_classes
        +int gate_mask
        +int interval_ns
    }

    class ResolvedTaprioConfig {
        +int base_time_ns
        +int cycle_time_ns
        +int num_tc
        +Tuple priority_map
        +Tuple queues
        +Tuple schedule
        +int flags
    }

    class ResolvedConfig {
        +str interface
        +DeviceIdentity device
        +ResolvedTaprioConfig taprio
        +StabProfile stab
        +ExecutionConfig execution
    }

    TaprioUserConfig "1" *-- "1..*" ScheduleConfig
    InterfaceGroupConfig "1" *-- "1..*" InterfaceConfig
    InterfaceGroupConfig "1" *-- "1" TaprioUserConfig
    InterfaceGroupConfig "1" *-- "1" ExecutionConfig
    UserConfig "1" *-- "1..*" InterfaceGroupConfig
    TaprioDeviceProfile "1" *-- "1..*" QueueConfig
    DeviceProfile "1" *-- "1" DeviceIdentity
    DeviceProfile "1" *-- "1" TaprioDeviceProfile
    DeviceProfile "1" *-- "1" StabProfile
    ResolvedTaprioConfig "1" *-- "1..*" ResolvedScheduleEntry
    ResolvedTaprioConfig "1" *-- "1..*" QueueConfig
    ResolvedConfig "1" *-- "1" DeviceIdentity
    ResolvedConfig "1" *-- "1" ResolvedTaprioConfig
    ResolvedConfig "1" *-- "1" StabProfile
    ResolvedConfig "1" *-- "1" ExecutionConfig
```

##### `ScheduleConfig`

利用者GCLの1エントリを表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class ScheduleConfig:
    open_traffic_classes: Tuple[int, ...]
    interval_ns: int
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `open_traffic_classes` | `Tuple[int, ...]` | 当該時間区間でgateを開くTraffic Class番号を保持する。空tupleを許可する。 |
| `interval_ns` | `int` | 当該状態を継続するナノ秒数を保持する。 |

`open_traffic_classes == ()`は全Traffic Classのgateを閉じた状態を意味する。

##### `TaprioUserConfig`

利用者GCL設定の`taprio`部分を表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class TaprioUserConfig:
    base_time_ns: int
    schedule: Tuple[ScheduleConfig, ...]
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `base_time_ns` | `int` | TAPRIOへ渡すbase-timeをナノ秒単位で保持する。 |
| `schedule` | `Tuple[ScheduleConfig, ...]` | 1件以上のGCLエントリを保持する。 |

cycle-timeは利用者入力ではなく派生値であるため, 本データクラスには保持しない。

##### `ExecutionConfig`

`tc`コマンドの実行条件を表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class ExecutionConfig:
    command_timeout_seconds: float
    max_attempts: int
    retry_interval_seconds: float
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `command_timeout_seconds` | `float` | `tc`コマンド1回の最大実行時間を秒単位で保持する。 |
| `max_attempts` | `int` | 初回実行を含む最大試行回数を保持する。 |
| `retry_interval_seconds` | `float` | タイムアウト後の再試行までの待機時間を秒単位で保持する。 |

##### `InterfaceConfig`

```python
@dataclasses.dataclass(frozen=True)
class InterfaceConfig:
    name: str
    device_profile: Optional[str]
    device_profile_file: Optional[str]
```

| フィールド | 型 | 用途 |
| --- | --- | --- |
| `name` | `str` | GCL適用対象NIC名を保持する。 |
| `device_profile` | `Optional[str]` | パッケージ提供の標準NICデバイスプロファイル名を保持する。 |
| `device_profile_file` | `Optional[str]` | 利用者指定NICデバイスプロファイルファイルのパスを保持する。 |

`device_profile`と`device_profile_file`は同時に値を持たない。両方が`None`の場合は設定解決時に`intel-i225-lm`を使用する。

##### `InterfaceGroupConfig`

```python
@dataclasses.dataclass(frozen=True)
class InterfaceGroupConfig:
    name: str
    interfaces: Tuple[InterfaceConfig, ...]
    taprio: TaprioUserConfig
    execution: ExecutionConfig
```

| フィールド | 型 | 用途 |
| --- | --- | --- |
| `name` | `str` | 利用者GCL設定内でインターフェースグループを識別する。 |
| `interfaces` | `Tuple[InterfaceConfig, ...]` | 同一GCLと実行条件を共有する1件以上のNICを保持する。 |
| `taprio` | `TaprioUserConfig` | グループ内のNICで共有するTAPRIO設定を保持する。 |
| `execution` | `ExecutionConfig` | グループ内のNICで共有する実行条件を保持する。 |

##### `UserConfig`

```python
@dataclasses.dataclass(frozen=True)
class UserConfig:
    version: int
    interface_groups: Tuple[InterfaceGroupConfig, ...]
```

| フィールド | 型 | 用途 |
| --- | --- | --- |
| `version` | `int` | 利用者GCL設定形式の版数を保持する。 |
| `interface_groups` | `Tuple[InterfaceGroupConfig, ...]` | 1件以上のインターフェースグループを設定ファイル記載順で保持する。 |

##### `DeviceIdentity`

NICデバイスプロファイルの識別情報を表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class DeviceIdentity:
    name: str
    vendor: str
    model: str
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `name` | `str` | NICデバイスプロファイル名を保持する。 |
| `vendor` | `str` | NIC製造元を表す文字列を保持する。 |
| `model` | `str` | NICモデルを表す文字列を保持する。 |

##### `QueueConfig`

TAPRIOのqueue指定1件を表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class QueueConfig:
    count: int
    offset: int
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `count` | `int` | 対象Traffic Classへ割り当てるqueue数を保持する。 |
| `offset` | `int` | queue割当ての開始位置を保持する。 |

##### `TaprioDeviceProfile`

NIC固有のTAPRIO設定を表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class TaprioDeviceProfile:
    num_tc: int
    priority_map: Tuple[int, ...]
    queues: Tuple[QueueConfig, ...]
    flags: int
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `num_tc` | `int` | 使用するTraffic Class数を保持する。 |
| `priority_map` | `Tuple[int, ...]` | 16個の通信優先度とTraffic Classの対応関係を保持する。 |
| `queues` | `Tuple[QueueConfig, ...]` | Traffic Classと送信queueの対応関係を保持する。 |
| `flags` | `int` | TAPRIOのflags値を保持する。Version 1ではfull-offloadを表す値2を使用する。 |

YAML上のキー名は`map`とするが, Python組み込み関数`map()`との識別を明確にするため, Pythonデータモデルでは`priority_map`というフィールド名を使用する。

##### `StabProfile`

NIC固有の`stab`設定を表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class StabProfile:
    mtu: int
    tsize: int
    overhead: int
    linklayer: str
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `mtu` | `int` | `stab mtu`へ指定する値を保持する。 |
| `tsize` | `int` | `stab tsize`へ指定する値を保持する。 |
| `overhead` | `int` | `stab overhead`へ指定する値を保持する。 |
| `linklayer` | `str` | `stab linklayer`へ指定する値を保持する。Version 1では`ethernet`を使用する。 |

##### `DeviceProfile`

NICデバイスプロファイル全体を表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class DeviceProfile:
    version: int
    device: DeviceIdentity
    taprio: TaprioDeviceProfile
    stab: StabProfile
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `version` | `int` | NICデバイスプロファイル形式の版数を保持する。 |
| `device` | `DeviceIdentity` | NICデバイスプロファイルの識別情報を保持する。 |
| `taprio` | `TaprioDeviceProfile` | NIC固有のTAPRIO設定を保持する。 |
| `stab` | `StabProfile` | NIC固有の`stab`設定を保持する。 |

##### `ResolvedScheduleEntry`

利用者GCLの1エントリをTAPRIOへ渡せる状態まで解決したデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class ResolvedScheduleEntry:
    open_traffic_classes: Tuple[int, ...]
    gate_mask: int
    interval_ns: int
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `open_traffic_classes` | `Tuple[int, ...]` | 元の利用者指定Traffic Classを診断および試験用に保持する。 |
| `gate_mask` | `int` | `open_traffic_classes`から算出したgate maskを保持する。 |
| `interval_ns` | `int` | 当該状態を継続するナノ秒数を保持する。 |

##### `ResolvedTaprioConfig`

利用者GCL設定とNICデバイスプロファイルを統合したTAPRIO設定を表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class ResolvedTaprioConfig:
    base_time_ns: int
    cycle_time_ns: int
    num_tc: int
    priority_map: Tuple[int, ...]
    queues: Tuple[QueueConfig, ...]
    schedule: Tuple[ResolvedScheduleEntry, ...]
    flags: int
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `base_time_ns` | `int` | TAPRIOへ指定するbase-timeを保持する。 |
| `cycle_time_ns` | `int` | 全`interval_ns`の合計から算出したcycle-timeを保持する。 |
| `num_tc` | `int` | NICデバイスプロファイルから取得したTraffic Class数を保持する。 |
| `priority_map` | `Tuple[int, ...]` | NICデバイスプロファイルから取得したpriority mapを保持する。 |
| `queues` | `Tuple[QueueConfig, ...]` | NICデバイスプロファイルから取得したqueue構成を保持する。 |
| `schedule` | `Tuple[ResolvedScheduleEntry, ...]` | gate mask算出済みのGCLを保持する。 |
| `flags` | `int` | NICデバイスプロファイルから取得したTAPRIO flagsを保持する。 |

##### `ResolvedConfig`

`setgcl.py`へ渡す最終実行設定を表すデータクラスである。

```python
@dataclasses.dataclass(frozen=True)
class ResolvedConfig:
    interface: str
    device: DeviceIdentity
    taprio: ResolvedTaprioConfig
    stab: StabProfile
    execution: ExecutionConfig
```

| フィールド | 型 | 意味 |
| --- | --- | --- |
| `interface` | `str` | GCL適用対象NIC名を保持する。 |
| `device` | `DeviceIdentity` | 使用したNICデバイスプロファイルの識別情報を保持する。 |
| `taprio` | `ResolvedTaprioConfig` | TAPRIOへ渡せる状態まで解決済みの設定を保持する。 |
| `stab` | `StabProfile` | `tc`へ渡す`stab`設定を保持する。 |
| `execution` | `ExecutionConfig` | `tc`実行時のタイムアウトおよび再試行条件を保持する。 |

#### `configuration.py`モジュールの責務

`configuration.py`は, 設定ファイルを読み込んで検証済みの不変データモデルへ変換する処理を担当する。`ptp-wait-ready`で採用している設定処理方式と同じ目的の処理については同方式を使用し, YAML位置情報保持, JSON Schema Draft 7検証, 既定値の再帰統合および意味検証を行う。

`configuration.py`は対象NICの存在確認または`tc`コマンド実行を行わない。これらは実行環境へ作用する処理であるため`setgcl.py`へ分離する。

#### `configuration.py`モジュールの提供機能

##### 補助データクラス

YAML位置情報を保持するため, 以下の補助データクラスを`configuration.py`に定義する。

```python
@dataclasses.dataclass(frozen=True)
class SourceLocation:
    line: int
    column: int


@dataclasses.dataclass(frozen=True)
class ConfigurationDocument:
    path: pathlib.Path
    data: Dict[str, Any]
    locations: Dict[Tuple[Any, ...], SourceLocation]
```

`SourceLocation`および`ConfigurationDocument`は設定読込処理の補助情報であり, 実行時モデルではないため`model.py`へ定義しない。

##### 例外

`configuration.py`では以下の例外を定義する。

| 例外 | 基底クラス | 用途 |
| --- | --- | --- |
| `ConfigurationError` | `RuntimeError` | 利用者GCL設定または利用者指定NICデバイスプロファイルの読込失敗, Schema違反, 意味違反および相関違反を表す。 |
| `SchemaResourceError` | `RuntimeError` | パッケージが提供するJSON Schemaの不存在, 読込失敗, JSON不正またはSchema自身の不正を表す。 |
| `DeviceProfileResourceError` | `RuntimeError` | パッケージが提供する標準NICデバイスプロファイルの不存在, 読込失敗または内容不正を表す。 |

利用者GCL設定の`device_profile_file`で指定したファイルの異常は`ConfigurationError`とし, パッケージ提供の標準profile異常だけを`DeviceProfileResourceError`とする。

##### 公開関数一覧

`configuration.py`は以下の公開関数を提供する。

| 関数 | 戻り値 | 機能 |
| --- | --- | --- |
| `get_user_configuration_schema_path()` | `pathlib.Path` | 利用者GCL設定Schemaのパスを返す。 |
| `get_device_profile_schema_path()` | `pathlib.Path` | NICデバイスプロファイルSchemaのパスを返す。 |
| `get_builtin_device_profile_path(profile_name)` | `pathlib.Path` | 標準profile名からパッケージ提供profileのパスを解決する。 |
| `load_configuration_document(path_value)` | `ConfigurationDocument` | YAML文書を読み込み, 値と位置情報を保持する。 |
| `load_user_configuration_schema()` | `Dict[str, Any]` | 利用者GCL設定Schemaを読み込む。 |
| `load_device_profile_schema()` | `Dict[str, Any]` | NICデバイスプロファイルSchemaを読み込む。 |
| `validate_configuration_document(document, schema)` | `None` | YAML文書をJSON Schemaで検証する。 |
| `load_and_validate_user_configuration(path_value)` | `Dict[str, Any]` | 利用者GCL設定を読み込み, Schema検証済みmappingを返す。 |
| `create_interface_group_default_settings()` | `Dict[str, Any]` | 1つのインターフェースグループへ適用する`taprio`および`execution`の組み込み既定値を生成する。 |
| `create_user_effective_settings(file_settings)` | `Dict[str, Any]` | 既定値へ利用者設定を統合した有効設定を生成する。 |
| `validate_user_effective_settings(settings)` | `None` | 利用者GCL設定の意味検証を行う。 |
| `create_user_config(file_settings)` | `UserConfig` | 有効設定を検証して`UserConfig`へ変換する。 |
| `load_and_validate_device_profile(path_value)` | `Dict[str, Any]` | NICデバイスプロファイルを読み込み, Schema検証済みmappingを返す。 |
| `validate_device_profile_settings(settings)` | `None` | NICデバイスプロファイルの意味検証を行う。 |
| `create_device_profile(settings)` | `DeviceProfile` | 検証済みprofileを`DeviceProfile`へ変換する。 |
| `load_builtin_device_profile(profile_name)` | `DeviceProfile` | パッケージ提供profileを読み込み`DeviceProfile`へ変換する。 |
| `load_device_profile_file(path_value)` | `DeviceProfile` | 利用者指定profileファイルを読み込み`DeviceProfile`へ変換する。 |
| `select_interface_configs(user_config, interface_name)` | `Tuple[Tuple[InterfaceGroupConfig, InterfaceConfig], ...]` | `--interface`指定に従って対象NICを設定ファイル記載順で選択する。 |
| `resolve_device_profile(interface_config)` | `DeviceProfile` | NICの`device_profile`または`device_profile_file`から使用するprofileを解決する。 |
| `validate_configuration_compatibility(interface_group, device_profile)` | `None` | インターフェースグループのGCLと対象NICのNICデバイスプロファイルの相関検証を行う。 |
| `create_resolved_config(interface_group, interface_config, device_profile)` | `ResolvedConfig` | 1 NIC分のgate maskおよびcycle-timeを算出し, `ResolvedConfig`を生成する。 |
| `create_resolved_configs(user_config, interface_name)` | `Tuple[ResolvedConfig, ...]` | 対象NICを選択し, NICごとのprofile解決と相関検証を行って複数の`ResolvedConfig`を記載順で生成する。 |

##### 利用者GCL設定の既定値

`create_interface_group_default_settings()`は1つのインターフェースグループへ適用する以下の既定値を生成する。

```yaml
taprio:
  base_time_ns: 0
  schedule:
    - open_traffic_classes: [0, 1]
      interval_ns: 300000
    - open_traffic_classes: [0, 2, 3]
      interval_ns: 200000
    - open_traffic_classes: [0, 3]
      interval_ns: 500000
execution:
  command_timeout_seconds: 5.0
  max_attempts: 3
  retry_interval_seconds: 1.0
```

`version`, `interface_groups`, 各グループの`name`, `interfaces`および各NICの`name`は利用者による指定を必須とし, 既定値を持たせない。`device_profile`と`device_profile_file`を両方省略したNICにはprofile解決時に`intel-i225-lm`を適用する。

`create_user_effective_settings()`は`create_interface_group_default_settings()`の結果を各インターフェースグループの`taprio`および`execution`へ適用する。mapping統合は再帰的に行うが, listは要素単位で統合せず利用者指定list全体で置換する。このため, `taprio.schedule`を指定した場合は当該グループの既定GCL全体を利用者指定GCLへ置換する。

##### 利用者GCL設定の意味検証

`validate_user_effective_settings()`では少なくとも以下を検証する。

- `version == 1`であること。
- `interface_groups`が1件以上存在すること。
- インターフェースグループ名が空文字列ではなく, 設定全体で重複していないこと。
- 各インターフェースグループの`interfaces`が1件以上存在すること。
- NIC名が空文字列ではなく, 全インターフェースグループを通じて重複していないこと。
- 各NICの`device_profile`と`device_profile_file`が同時指定されていないこと。
- 各グループの`base_time_ns`が0以上であること。
- 各グループの`schedule`が1件以上存在すること。
- 各`open_traffic_classes`内でTraffic Class番号が重複していないこと。
- Traffic Class番号が0以上であること。
- `interval_ns`が1以上であること。
- `command_timeout_seconds`が0より大きいこと。
- `max_attempts`が1以上であること。
- `retry_interval_seconds`が0以上であること。
- 数値項目にPythonの`bool`値を受理しないこと。

Traffic Class番号が`num_tc`未満であることはNICデバイスプロファイルが必要なため, NICごとの`validate_configuration_compatibility()`で検証する。

##### NICデバイスプロファイルの意味検証

`validate_device_profile_settings()`では少なくとも以下を検証する。

- `version == 1`であること。
- `device.name`, `device.vendor`および`device.model`が空文字列ではないこと。
- `1 <= num_tc <= 16`であること。
- `priority_map`の要素数が16であること。
- `priority_map`の各値が0以上`num_tc`未満であること。
- `queues`の要素数が`num_tc`と一致すること。
- 各queueの`count`が1以上であること。
- 各queueの`offset`が0以上であること。
- queue範囲が相互に重複しないこと。
- Version 1では`flags == 2`であること。
- `stab.mtu`が1以上であること。
- `stab.tsize`が1以上であること。
- `stab.overhead`が整数であること。
- Version 1では`stab.linklayer == "ethernet"`であること。

##### 利用者GCL設定とNICデバイスプロファイルの相関検証

`validate_configuration_compatibility()`は1つの`InterfaceGroupConfig`と1つの`DeviceProfile`の組み合わせについて少なくとも以下を検証する。

- グループ内の全`open_traffic_classes`のTraffic Class番号が対象NICの`device_profile.taprio.num_tc`未満であること。
- GCLから算出したcycle-timeが実装で使用する数値範囲内であること。
- `base_time_ns`が0以上`9223372036854775807`以下であること。
- 各`interval_ns`が1以上`4294967295`以下であること。
- GCLから算出したcycle-timeが`2147483647`ナノ秒以下であること。

同一グループに異なるNICデバイスプロファイルを使用するNICが存在する場合は, 同じGCLについてNICごとに相関検証を行う。1 NICでも不整合を検出した場合は, 全対象NICのGCL適用開始前に異常終了する。

`interval_ns`はTAPRIOのschedule entryで`u32`として扱われるため上限を`4294967295`とする。base-timeは`s64`として扱われるため, setgclが許可する非負値の上限を`9223372036854775807`とする。setgclはcycle-timeを明示指定せずschedule entryの合計から算出するが, Linux kernelはこの算出値が`INT_MAX`を超える場合に拒否するため, cycle-timeの上限を`2147483647`ナノ秒とする。リンク速度に依存するschedule entryの最小実行可能時間はkernel側の実行時検証へ委譲する。

#### `cli.py`モジュールの責務

`cli.py`はコマンドラインインターフェースとアプリケーション全体の処理順序を担当する。設定ファイルの内容検証や`tc`コマンド引数生成は行わず, 各責務を`configuration.py`および`setgcl.py`へ委譲する。

#### `cli.py`モジュールの提供機能

`cli.py`は現行骨格の以下の公開関数を維持し, 外部機能仕様に合わせて処理を追加する。

| 関数 | 戻り値 | 機能 |
| --- | --- | --- |
| `build_parser()` | `argparse.ArgumentParser` | `--config`, `--interface`, `--verbose`, `--help`および`--version`を解析するparserを生成する。 |
| `main()` | `int` | CLI解析, 設定読込, 対象NIC選択, 複数`ResolvedConfig`生成, GCL適用および最上位例外処理を順番に実行する。 |

`cli.py`は終了状態を表す`ExitCode`列挙型も提供する。終了コードの対応は外部機能仕様`Readme.md`の11章と一致させる。

`--interface`を省略した場合は利用者GCL設定に含まれる全NICを設定ファイル記載順で対象とする。指定した場合は設定全体から同名NICを1件選択し, 存在しない場合は`ConfigurationError`としてGCL適用前に終了する。NICデバイスプロファイルの選択はCLIではなく利用者GCL設定内で行う。

`cli.py`は`ExitCode`を定義し, 正常終了を0, 利用者設定異常を10, NIC不存在を11, `tc`起動失敗を20, `tc`非0終了を21, `tc`タイムアウトを22, パッケージ資源または内部異常を99, 割込みを130として返す。コマンドライン書式異常は`argparse`が2を返す。利用者設定異常は`Configuration error: <詳細>`, パッケージ資源異常は`Package resource error: <詳細>`としてログ出力し, 実行系異常は`setgcl.py`で生成した具体的な異常メッセージをログ出力する。

#### `setgcl.py`モジュールの責務

`setgcl.py`はLinux OS上のNICと`tc`コマンドへ作用する処理を担当する。設定ファイルの読込や既定値統合を行わず, `configuration.py`が生成した`ResolvedConfig`だけを入力とする。

主な責務は以下である。

- 1 NIC分の`ResolvedConfig`を入力とした対象NICの存在確認。
- `ResolvedConfig`から`tc qdisc replace`用argvを生成する処理。
- shellを使用しない`subprocess.run()`による`tc`実行。
- `command_timeout_seconds`を使用した実行時間制限。
- `max_attempts`および`retry_interval_seconds`を使用したTimeoutExpired時の再試行。
- `tc`が0以外で終了した場合の即時異常終了。
- `tc`実行結果として得られる終了状態, stdoutおよびstderrの保持。

CLIはGCL適用開始前に全対象`ResolvedConfig`についてNIC存在確認処理を呼び出す。`setgcl.py`は1 NIC分の存在確認だけを担当し, 複数NICの反復順序を認識しない。

NIC存在確認に使用する具体的なLinux OSインターフェースは, 同目的の既存実装およびLinux公式仕様を確認してから確定する。

#### `core_i18n.py`モジュールの責務

`core_i18n.py`は利用者向けメッセージの翻訳処理を提供する。現行の`gettext_message(message: str) -> str`を基本として使用し, 設定処理やGCL適用処理を保持しない。

#### `_config.py`モジュールの責務

`_config.py`はconfigure処理によって生成され, 以下の値を提供する。

| 値 | 用途 |
| --- | --- |
| `PACKAGE_NAME` | パッケージ名の表示に使用する。 |
| `PACKAGE_VERSION` | `--version`の表示に使用する。 |
| `SYSCONFDIR` | 設定ファイル配置先を解決する際に使用する。 |
| `DATADIR` | 標準NICデバイスプロファイル等の共有データ配置先を解決する際に使用する。 |

#### `__init__.py`モジュールの責務

`__init__.py`は`setgcl` Pythonパッケージを定義する。アプリケーション処理または設定処理は保持しない。

## データモデル

### 全体データフロー

`setgcl`で扱う主要データの変換関係を以下に示す。

```mermaid
flowchart LR
    UCY["利用者GCL YAML"] --> UCD["ConfigurationDocument"]
    UCD --> UMAP["Schema検証済み Mapping"]
    UMAP --> UEFF["グループごとの既定値統合"]
    UEFF --> UCFG["UserConfig"]
    UCFG --> SEL["対象NIC選択"]
    SEL --> PAIR["InterfaceGroupConfig + InterfaceConfig"]

    PAIR --> PRESOLVE["NICごとのprofile解決"]
    DPY["NIC profile YAML"] --> PRESOLVE
    PRESOLVE --> DCFG["DeviceProfile"]

    PAIR --> RESOLVE["意味・相関検証 + 派生値算出"]
    DCFG --> RESOLVE
    RESOLVE --> RCFG["ResolvedConfig"]
    RCFG --> RLIST["Tuple[ResolvedConfig, ...]"]

    RLIST --> ARGV["NICごとのtc argv"]
    ARGV --> PROC["tc qdisc replace"]
    PROC --> RESULT["終了状態 / stdout / stderr"]
```

`ConfigurationDocument`およびMappingは設定読込処理中だけ使用する一時データである。`ResolvedConfig`は1 NIC分の実行設定を表し, 複数NICを対象とする場合は設定ファイル記載順の`Tuple[ResolvedConfig, ...]`として保持する。

### 利用者GCL設定から`UserConfig`への対応

| YAML項目 | 内部データ |
| --- | --- |
| `version` | `UserConfig.version` |
| `interface_groups[]` | `UserConfig.interface_groups[]` |
| `interface_groups[].name` | `InterfaceGroupConfig.name` |
| `interface_groups[].interfaces[]` | `InterfaceGroupConfig.interfaces[]` |
| `interface_groups[].interfaces[].name` | `InterfaceConfig.name` |
| `interface_groups[].interfaces[].device_profile` | `InterfaceConfig.device_profile` |
| `interface_groups[].interfaces[].device_profile_file` | `InterfaceConfig.device_profile_file` |
| `interface_groups[].taprio.base_time_ns` | `InterfaceGroupConfig.taprio.base_time_ns` |
| `interface_groups[].taprio.schedule[]` | `InterfaceGroupConfig.taprio.schedule[]` |
| `interface_groups[].taprio.schedule[].open_traffic_classes` | `ScheduleConfig.open_traffic_classes` |
| `interface_groups[].taprio.schedule[].interval_ns` | `ScheduleConfig.interval_ns` |
| `interface_groups[].execution.command_timeout_seconds` | `InterfaceGroupConfig.execution.command_timeout_seconds` |
| `interface_groups[].execution.max_attempts` | `InterfaceGroupConfig.execution.max_attempts` |
| `interface_groups[].execution.retry_interval_seconds` | `InterfaceGroupConfig.execution.retry_interval_seconds` |

### NICデバイスプロファイルから`DeviceProfile`への対応

| YAML項目 | 内部データ |
| --- | --- |
| `version` | `DeviceProfile.version` |
| `device.name` | `DeviceProfile.device.name` |
| `device.vendor` | `DeviceProfile.device.vendor` |
| `device.model` | `DeviceProfile.device.model` |
| `taprio.num_tc` | `DeviceProfile.taprio.num_tc` |
| `taprio.map` | `DeviceProfile.taprio.priority_map` |
| `taprio.queues[].count` | `QueueConfig.count` |
| `taprio.queues[].offset` | `QueueConfig.offset` |
| `taprio.flags` | `DeviceProfile.taprio.flags` |
| `stab.mtu` | `DeviceProfile.stab.mtu` |
| `stab.tsize` | `DeviceProfile.stab.tsize` |
| `stab.overhead` | `DeviceProfile.stab.overhead` |
| `stab.linklayer` | `DeviceProfile.stab.linklayer` |

### `ResolvedConfig`の生成規則

`ResolvedConfig`は1つの`InterfaceGroupConfig`, そのグループに属する1つの`InterfaceConfig`および当該NIC用`DeviceProfile`を統合して1 NIC分を生成する。

| 派生値 | 算出規則 |
| --- | --- |
| `ResolvedScheduleEntry.gate_mask` | `sum(2 ** traffic_class for traffic_class in open_traffic_classes)` |
| `ResolvedTaprioConfig.cycle_time_ns` | `sum(entry.interval_ns for entry in schedule)` |

同じインターフェースグループのNICでは同一のscheduleから派生値を計算するが, `num_tc`, `priority_map`, `queues`, `flags`および`stab`はNICごとの`DeviceProfile`から取得する。

算術で表現可能なgate mask生成にビット演算を使用しない。

## 設定処理方式

### YAML読込と位置情報保持

`configuration.py`は`ptp-wait-ready`で使用している方式と同様に, YAMLの値とノード情報を両方読み込み, キーパスごとの行番号と列番号を`ConfigurationDocument.locations`へ保持する。

Schema違反または意味違反を報告する際は, 検証対象のパスに最も近い位置情報を取得し, 利用者が設定ファイル上の原因箇所を特定できる情報を付加する。

### YAML文書の受入条件

以下の条件を満たすYAMLだけを設定文書として受理する。

- UTF-8で読み取れること。
- YAML文書が空ではないこと。
- 1ファイル内のYAML文書が1文書であること。
- root要素がmappingであること。
- YAML 1.1で暗黙に真偽値として扱われる`yes`, `no`, `on`および`off`を設定値として誤受理しないこと。

### JSON Schema検証

利用者GCL設定とNICデバイスプロファイルで別々のJSON Schemaを使用する。Schema自体は`Draft7Validator.check_schema()`で検証してから設定値検証へ使用する。

Schema検証で複数のエラーを検出した場合は最初の1件だけで停止せず, 取得可能なエラーを収集し, YAML上の位置順に整理して報告する。

### 既定値統合

利用者GCL設定だけに既定値統合を適用する。`taprio`および`execution`の既定値はインターフェースグループごとに適用する。mappingは再帰的に統合し, listは要素単位で統合せず利用者指定list全体で置換する。

NICデバイスプロファイルは完全なNIC定義として扱い, 欠落項目へ既定値を補完しない。

### 設定処理と実行処理の境界

`configuration.py`は対象NICの選択, NICごとのprofile解決, 相関検証および`ResolvedConfig`生成までを担当し, その後の実行環境への作用を`setgcl.py`へ委譲する。

```mermaid
flowchart LR
    A["設定ファイル"] --> B["configuration.py"]
    C["--interface"] --> B
    B --> D["Tuple[ResolvedConfig, ...]"]
    D --> E["cli.pyが1件ずつsetgcl.pyへ渡す"]
    E --> F["Linux OS / tc"]
```

この境界により, `setgcl.py`はYAML, JSON Schema, インターフェースグループ, 既定値またはprofile選択方法を認識せず, 1 NIC分の`ResolvedConfig`だけから同一の実行動作を行う。

複数NICを対象とする場合は, 全対象NICの`ResolvedConfig`生成とNIC存在確認が完了してから最初のGCL適用を開始する。GCL適用開始後の実行順序とfail-fast制御は`cli.py`が担当し, `setgcl.py`は1 NIC分の処理だけを担当する。

## 例外設計

### 設定系例外

設定処理では, 原因と利用者の修正可能性を区別するため, 以下の例外を使用する。

| 例外 | 原因 | 利用者による修正 |
| --- | --- | --- |
| `ConfigurationError` | 利用者GCL設定または利用者指定profileの不正, 未知の標準profile名, 利用者設定とprofileの不整合 | 可能 |
| `SchemaResourceError` | パッケージ提供Schemaの不存在または破損 | 通常は不可 |
| `DeviceProfileResourceError` | パッケージ提供標準profileの不存在または破損 | 通常は不可 |

### 実行系異常

`setgcl.py`では`SetgclError`を実行系異常の基底例外とし, 以下の派生例外を使用する。

| 例外 | 原因 | CLI終了コード |
| --- | --- | ---: |
| `InterfaceNotFoundError` | 対象NICが`/sys/class/net`配下に存在しない。 | `11` |
| `TcCommandExecutionError` | `tc`コマンドを起動できない。 | `20` |
| `TcCommandFailedError` | `tc`コマンドが0以外の終了状態を返した。 | `21` |
| `TcCommandTimeoutError` | `tc`コマンドが最大試行回数までタイムアウトした。 | `22` |

利用者GCL設定に起因する`ConfigurationError`は終了コード`10`とし, パッケージ提供Schema/profile資源の異常および想定外内部異常は終了コード`99`とする。KeyboardInterruptは終了コード`130`とする。コマンドライン書式異常は`argparse`が終了コード`2`を返す。

## 実装上の共通方針

- 同目的の既存処理は`ptp-wait-ready`の実装方式を踏襲する。
- Pythonファイル内の全変数へ型ヒントを付与する。
- データクラス, 公開関数, private関数およびメソッドへ規約に従ったDocstringを記載する。
- 利用者向けおよびデバッグ用メッセージは英語で記載し, ソースコードコメントは日本語で記載する。
- `tc`コマンド実行にはshellを使用せず, argv形式で`subprocess.run()`を使用する。
- `tc`コマンド実行には必ずタイムアウトを設定し, タイムアウト値, 最大試行回数および再試行間隔を`ExecutionConfig`から取得する。
- タイムアウトだけを再試行対象とし, 0以外の終了状態は再試行しない。
- 設定不備, Schema不備, NIC不存在など, 同じ入力で再実行しても改善しない異常に再試行を適用しない。
- 複数NICを対象とする場合は全対象NICを事前検証し, 設定不備またはNIC不存在を検出した状態で一部NICだけへGCLを適用しない。
- GCL適用開始後にNIC単位の実行異常を検出した場合は後続NICへ進まず, 既に成功したNICの設定をrollbackしない。
- テストでは正常系だけでなく, 各設定値の境界値, 範囲外値, 設定値組合せ, TimeoutExpired, `tc`非0終了および再試行上限を確認する。

## 確定済み設計事項

これまで未確定としていた以下の項目は, 実装およびLinux Traffic Controlの公式実装確認に基づき確定した。

1. TAPRIO時間値の上限。
   - `interval_ns`: `4294967295`ナノ秒。
   - `base_time_ns`: `9223372036854775807`ナノ秒。
   - cycle-time: `2147483647`ナノ秒。
2. 対象NICの存在確認方式。
   - `ptp-wait-ready`と同じく`/sys/class/net/<NIC名>`の存在を確認する。
3. 実行系例外, CLI終了コードおよび出力メッセージ。
   - 本書の例外設計および外部機能仕様`Readme.md`の「終了コードとメッセージ」に従う。
