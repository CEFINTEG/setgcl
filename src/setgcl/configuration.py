#
# -*- mode: python; coding: utf-8 -*-
# SPDX-License-Identifier: BSD-2-Clause
#
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)
# This file is distributed under the two-clause BSD license.
# For the full text of the license, see the LICENSE file in the project root directory.
# このファイルは2条項BSDライセンスの下で配布されています。
# ライセンス全文はプロジェクト直下の LICENSE を参照してください。
#
# OpenAI's ChatGPT partially generated this code.
# Author has modified some parts.
# OpenAIのChatGPTがこのコードの一部を生成しました。
# 著者が修正している部分があります。

"""setgclのYAML設定ファイル読込および検証処理を提供する。

利用者GCL設定とNICデバイスプロファイルをPyYAMLで読み込み, JSON Schema
Draft 7で構造検証した後に意味検証を行う。利用者GCL設定では組み込み既定値を
統合し, NICデバイスプロファイルとの相関検証後に実行用設定を生成する。

Examples:
    >>> defaults = create_interface_group_default_settings()
    >>> defaults["execution"]["max_attempts"]
    3
"""

from __future__ import annotations

from typing import Any, Dict, Mapping, MutableMapping, Optional, Sequence, Tuple

import collections.abc
import copy
import dataclasses
import json
import pathlib
import sys

import yaml
from jsonschema import Draft7Validator
from jsonschema.exceptions import SchemaError, ValidationError

#
# パッケージ実行時と単独doctest実行時で同じモデル定義を使用するための読込
#
if __package__:
    from ._config import DATADIR
    from .model import (
        DeviceIdentity,
        DeviceProfile,
        ExecutionConfig,
        InterfaceConfig,
        InterfaceGroupConfig,
        QueueConfig,
        ResolvedConfig,
        ResolvedScheduleEntry,
        ResolvedTaprioConfig,
        ScheduleConfig,
        StabProfile,
        TaprioDeviceProfile,
        TaprioUserConfig,
        UserConfig,
    )
else:
    from _config import DATADIR
    from model import (
        DeviceIdentity,
        DeviceProfile,
        ExecutionConfig,
        InterfaceConfig,
        InterfaceGroupConfig,
        QueueConfig,
        ResolvedConfig,
        ResolvedScheduleEntry,
        ResolvedTaprioConfig,
        ScheduleConfig,
        StabProfile,
        TaprioDeviceProfile,
        TaprioUserConfig,
        UserConfig,
    )


USER_CONFIGURATION_SCHEMA_FILE_NAME = "setgcl-config.schema.json"
DEVICE_PROFILE_SCHEMA_FILE_NAME = "device-profile.schema.json"
BUILTIN_DEVICE_PROFILE_FILES: Dict[str, str] = {
    "intel-i225-lm": "intel-i225-lm.yaml",
}
DEFAULT_DEVICE_PROFILE_NAME = "intel-i225-lm"

#
# Linux TAPRIOのnetlink属性型とkernel cycle-time検証に対応する時間値上限
#
TAPRIO_BASE_TIME_MAX_NS: int = 2 ** 63 - 1
TAPRIO_INTERVAL_MAX_NS: int = 2 ** 32 - 1
TAPRIO_CYCLE_TIME_MAX_NS: int = 2 ** 31 - 1


class ConfigurationError(RuntimeError):
    """利用者が指定した設定内容の誤りを表す例外である。

    Examples:
        >>> error = ConfigurationError("invalid configuration")
        >>> str(error)
        'invalid configuration'
    """


class SchemaResourceError(RuntimeError):
    """インストール済みJSON Schemaの異常を表す例外である。

    Examples:
        >>> error = SchemaResourceError("schema not found")
        >>> str(error)
        'schema not found'
    """


class DeviceProfileResourceError(RuntimeError):
    """パッケージ提供NICデバイスプロファイルの異常を表す例外である。

    Examples:
        >>> error = DeviceProfileResourceError("profile not found")
        >>> str(error)
        'profile not found'
    """


@dataclasses.dataclass(frozen=True)
class SourceLocation:
    """YAML要素のソース位置を保持するデータクラスである。

    Attributes:
        line (int): 1から始まる行番号である。
        column (int): 1から始まる列番号である。

    Examples:
        >>> location = SourceLocation(3, 5)
        >>> location.line
        3
    """

    line: int
    column: int


@dataclasses.dataclass(frozen=True)
class ConfigurationDocument:
    """読込済みYAML設定と位置情報を保持するデータクラスである。

    Attributes:
        path (pathlib.Path): 読み込んだ設定ファイルである。
        data (Dict[str, Any]): YAMLから生成した設定データである。
        locations (Dict[Tuple[Any, ...], SourceLocation]): YAMLキーへのパスと
            ソース位置の対応表である。

    Examples:
        >>> document = ConfigurationDocument(
        ...     pathlib.Path("sample.yaml"),
        ...     {"version": 1},
        ...     {("version",): SourceLocation(1, 1)},
        ... )
        >>> document.data["version"]
        1
    """

    path: pathlib.Path
    data: Dict[str, Any]
    locations: Dict[Tuple[Any, ...], SourceLocation]


def get_user_configuration_schema_path() -> pathlib.Path:
    """利用者GCL設定用JSON Schemaのパスを取得する。

    Returns:
        pathlib.Path: 利用者GCL設定Schemaのパスである。

    Examples:
        >>> get_user_configuration_schema_path().name
        'setgcl-config.schema.json'
    """
    #
    # Pythonモジュールと同じディレクトリ配下にあるSchemaを参照することで
    # インストール先による絶対パス差異を吸収する。
    #
    schema_path: pathlib.Path = (
        pathlib.Path(__file__).resolve().parent
        / "schema"
        / USER_CONFIGURATION_SCHEMA_FILE_NAME
    )
    return schema_path


def get_device_profile_schema_path() -> pathlib.Path:
    """NICデバイスプロファイル用JSON Schemaのパスを取得する。

    Returns:
        pathlib.Path: NICデバイスプロファイルSchemaのパスである。

    Examples:
        >>> get_device_profile_schema_path().name
        'device-profile.schema.json'
    """
    #
    # 利用者設定Schemaと同じ配置規則を使用してSchema資源の解決方式を統一する。
    #
    schema_path: pathlib.Path = (
        pathlib.Path(__file__).resolve().parent
        / "schema"
        / DEVICE_PROFILE_SCHEMA_FILE_NAME
    )
    return schema_path


def get_builtin_device_profile_path(profile_name: str) -> pathlib.Path:
    """標準NICデバイスプロファイル名からファイルパスを取得する。

    Args:
        profile_name (str): パッケージが提供するNICデバイスプロファイル名である。

    Returns:
        pathlib.Path: 標準NICデバイスプロファイルのパスである。

    Raises:
        ConfigurationError: 未知の標準profile名を指定した場合に送出する。

    Examples:
        >>> get_builtin_device_profile_path("intel-i225-lm").name
        'intel-i225-lm.yaml'
    """
    #
    # 任意パス展開を許可せず既知profile名だけをパッケージ資源へ対応付ける。
    #
    file_name: Optional[str] = BUILTIN_DEVICE_PROFILE_FILES.get(profile_name)
    if file_name is None:
        raise ConfigurationError(
            f"Unknown built-in device profile: {profile_name}"
        )

    profile_path: pathlib.Path = (
        pathlib.Path(DATADIR)
        / "setgcl"
        / "device-profiles"
        / file_name
    )
    return profile_path


def _deep_merge(
    base: MutableMapping[str, Any],
    overlay: Mapping[str, Any],
) -> None:
    """階層化された設定値を再帰的に上書きする。

    listは要素単位に統合せず, overlay側のlist全体で置換する。

    Args:
        base (MutableMapping[str, Any]): 上書き対象の設定である。
        overlay (Mapping[str, Any]): 上書きする設定である。

    Examples:
        >>> base = {"taprio": {"base_time_ns": 0, "schedule": [1, 2]}}
        >>> _deep_merge(base, {"taprio": {"schedule": [3]}})
        >>> base["taprio"]
        {'base_time_ns': 0, 'schedule': [3]}
    """
    #
    # mapping同士だけを再帰統合し, listやscalarは利用者指定全体で置換する。
    #
    key: str
    value: Any
    for key, value in overlay.items():
        current_value: Any = base.get(key)
        if (
            isinstance(current_value, collections.abc.MutableMapping)
            and isinstance(value, collections.abc.Mapping)
        ):
            _deep_merge(current_value, value)
            continue
        base[key] = copy.deepcopy(value)


def _record_node_locations(
    node: yaml.nodes.Node,
    path: Tuple[Any, ...],
    locations: Dict[Tuple[Any, ...], SourceLocation],
) -> None:
    """YAMLノードツリーから設定パスと位置情報を収集する。

    Args:
        node (yaml.nodes.Node): 走査対象のYAMLノードである。
        path (Tuple[Any, ...]): 現在ノードに対応する設定パスである。
        locations (Dict[Tuple[Any, ...], SourceLocation]): 位置情報の格納先である。

    Examples:
        >>> node = yaml.compose("version: 1\\n", Loader=yaml.SafeLoader)
        >>> locations = {}
        >>> _record_node_locations(node, tuple(), locations)
        >>> locations[("version",)].line
        1
    """
    #
    # mappingではキー位置を記録してSchemaエラーを設定項目へ対応付ける。
    #
    if isinstance(node, yaml.nodes.MappingNode):
        key_node: yaml.nodes.Node
        value_node: yaml.nodes.Node
        for key_node, value_node in node.value:
            key: str = str(key_node.value)
            child_path: Tuple[Any, ...] = path + (key,)
            locations[child_path] = SourceLocation(
                key_node.start_mark.line + 1,
                key_node.start_mark.column + 1,
            )
            _record_node_locations(value_node, child_path, locations)
        return

    #
    # sequenceでは要素位置を記録してGCL各entryのエラー位置を特定可能にする。
    #
    if isinstance(node, yaml.nodes.SequenceNode):
        index: int
        sequence_node: yaml.nodes.Node
        for index, sequence_node in enumerate(node.value):
            child_path = path + (index,)
            locations[child_path] = SourceLocation(
                sequence_node.start_mark.line + 1,
                sequence_node.start_mark.column + 1,
            )
            _record_node_locations(sequence_node, child_path, locations)


def _validate_boolean_literals(
    node: yaml.nodes.Node,
    path: pathlib.Path,
) -> None:
    """YAMLの真偽値表記を``true``または``false``に限定する。

    PyYAML 5系はYAML 1.1として``yes``, ``no``, ``on``, ``off``等も
    真偽値として解釈するため, 設定値の意図しない型変換を拒否する。

    Args:
        node (yaml.nodes.Node): 検証対象のYAMLノードである。
        path (pathlib.Path): 設定ファイルのパスである。

    Raises:
        ConfigurationError: 許可していない真偽値表記を検出した場合に送出する。

    Examples:
        >>> node = yaml.compose("check: true\\n", Loader=yaml.SafeLoader)
        >>> _validate_boolean_literals(node, pathlib.Path("sample.yaml"))
    """
    #
    # 真偽値scalarは小文字のtrue/falseだけを受理して環境差異を排除する。
    #
    if isinstance(node, yaml.nodes.ScalarNode):
        if (
            node.tag == "tag:yaml.org,2002:bool"
            and node.value not in {"true", "false"}
        ):
            raise ConfigurationError(
                f"{path}:{node.start_mark.line + 1}:"
                f"{node.start_mark.column + 1}: boolean values must be written "
                "as true or false"
            )
        return

    #
    # mappingとsequenceの値を再帰走査してネスト位置でも同じ規則を適用する。
    #
    if isinstance(node, yaml.nodes.MappingNode):
        key_node: yaml.nodes.Node
        value_node: yaml.nodes.Node
        for key_node, value_node in node.value:
            _ = key_node
            _validate_boolean_literals(value_node, path)
        return

    if isinstance(node, yaml.nodes.SequenceNode):
        sequence_node: yaml.nodes.Node
        for sequence_node in node.value:
            _validate_boolean_literals(sequence_node, path)


def _format_yaml_error(path: pathlib.Path, error: yaml.YAMLError) -> str:
    """PyYAML例外を利用者向けメッセージへ変換する。

    Args:
        path (pathlib.Path): 読込対象の設定ファイルである。
        error (yaml.YAMLError): PyYAMLが送出した例外である。

    Returns:
        str: ファイル名と取得可能な行列情報を含むメッセージである。

    Examples:
        >>> message = _format_yaml_error(
        ...     pathlib.Path("sample.yaml"), yaml.YAMLError("bad yaml")
        ... )
        >>> "sample.yaml" in message
        True
    """
    #
    # PyYAML例外が位置情報を持つ場合は原因箇所を直接示す。
    #
    mark: Any = getattr(error, "problem_mark", None)
    if mark is not None:
        detail: str = str(getattr(error, "problem", None) or error)
        return (
            f"{path}:{mark.line + 1}:{mark.column + 1}: "
            f"YAML syntax error: {detail}"
        )

    return f"{path}: YAML syntax error: {error}"


def load_configuration_document(path_value: str) -> ConfigurationDocument:
    """YAML設定ファイルを読み込み, 位置情報付き文書として返す。

    Args:
        path_value (str): 読み込むYAML設定ファイルのパスである。

    Returns:
        ConfigurationDocument: 設定値とYAML位置情報である。

    Raises:
        ConfigurationError: 読込失敗, YAML構文不正, 空文書, 複数文書または
            rootがmappingではない場合に送出する。

    Examples:
        >>> import tempfile
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     path = pathlib.Path(directory) / "sample.yaml"
        ...     _ = path.write_text("version: 1\\n", encoding="utf-8")
        ...     document = load_configuration_document(str(path))
        ...     document.data["version"]
        1
    """
    #
    # ファイルパスを一度pathlib.Pathへ変換して以降のエラー表示を統一する。
    #
    path: pathlib.Path = pathlib.Path(path_value)

    #
    # 設定ファイルは仕様上UTF-8のみ受理し, 読込失敗を利用者設定異常として返す。
    #
    try:
        text: str = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ConfigurationError(
            f"Failed to read configuration file {path}: {exc}"
        ) from exc

    #
    # 値とYAMLノード位置を同一テキストから別々に解析して値と位置を対応付ける。
    #
    try:
        documents: Sequence[Any] = list(yaml.safe_load_all(text))
        nodes: Sequence[Optional[yaml.nodes.Node]] = list(
            yaml.compose_all(text, Loader=yaml.SafeLoader)
        )
    except yaml.YAMLError as exc:
        raise ConfigurationError(_format_yaml_error(path, exc)) from exc

    #
    # 空文書と複数文書を早期に拒否して後続処理の入力形式を単一mappingへ限定する。
    #
    if not documents or not nodes:
        raise ConfigurationError(f"{path}: configuration file is empty")
    if len(documents) != 1 or len(nodes) != 1:
        raise ConfigurationError(
            f"{path}: exactly one YAML document is required"
        )

    document: Any = documents[0]
    node: Optional[yaml.nodes.Node] = nodes[0]
    if document is None or node is None:
        raise ConfigurationError(f"{path}: configuration file is empty")
    if not isinstance(document, dict):
        raise ConfigurationError(
            f"{path}: configuration root must be a mapping"
        )

    #
    # 位置情報と真偽値表記を値検証前に確定してSchemaエラーへ利用可能にする。
    #
    locations: Dict[Tuple[Any, ...], SourceLocation] = {}
    _record_node_locations(node, tuple(), locations)
    _validate_boolean_literals(node, path)

    data: Dict[str, Any] = document
    return ConfigurationDocument(path, data, locations)


def _load_json_schema(schema_path: pathlib.Path) -> Dict[str, Any]:
    """JSON Schema Draft 7資源を読み込んでSchema自体を検証する。

    Args:
        schema_path (pathlib.Path): 読み込むJSON Schemaファイルである。

    Returns:
        Dict[str, Any]: 検証済みJSON Schemaである。

    Raises:
        SchemaResourceError: 読込失敗, JSON不正またはSchema不正の場合に送出する。

    Examples:
        >>> import tempfile
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     path = pathlib.Path(directory) / "schema.json"
        ...     _ = path.write_text(
        ...         '{"$schema":"http://json-schema.org/draft-07/schema#",'
        ...         '"type":"object"}',
        ...         encoding="utf-8",
        ...     )
        ...     schema = _load_json_schema(path)
        ...     schema["type"]
        'object'
    """
    #
    # Schema資源の読込異常を利用者設定異常と分離してパッケージ不整合を識別する。
    #
    try:
        with schema_path.open("r", encoding="utf-8") as stream:
            schema_value: Any = json.load(stream)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SchemaResourceError(
            f"Failed to load configuration schema {schema_path}: {exc}"
        ) from exc

    if not isinstance(schema_value, dict):
        raise SchemaResourceError(
            f"Invalid configuration schema {schema_path}: root must be an object"
        )

    schema: Dict[str, Any] = schema_value
    try:
        Draft7Validator.check_schema(schema)
    except SchemaError as exc:
        raise SchemaResourceError(
            f"Invalid configuration schema {schema_path}: {exc.message}"
        ) from exc

    return schema


def load_user_configuration_schema() -> Dict[str, Any]:
    """利用者GCL設定用JSON Schemaを読み込む。

    Returns:
        Dict[str, Any]: 利用者GCL設定用Schemaである。

    Raises:
        SchemaResourceError: Schema資源に異常がある場合に送出する。

    Examples:
        >>> load_user_configuration_schema()["$schema"]
        'http://json-schema.org/draft-07/schema#'
    """
    schema: Dict[str, Any] = _load_json_schema(
        get_user_configuration_schema_path()
    )
    return schema


def load_device_profile_schema() -> Dict[str, Any]:
    """NICデバイスプロファイル用JSON Schemaを読み込む。

    Returns:
        Dict[str, Any]: NICデバイスプロファイル用Schemaである。

    Raises:
        SchemaResourceError: Schema資源に異常がある場合に送出する。

    Examples:
        >>> load_device_profile_schema()["$schema"]
        'http://json-schema.org/draft-07/schema#'
    """
    schema: Dict[str, Any] = _load_json_schema(
        get_device_profile_schema_path()
    )
    return schema


def _validation_error_path(error: ValidationError) -> Tuple[Any, ...]:
    """JSON Schema検証エラーに対応する設定パスを取得する。

    additionalProperties違反では未知キー自身までパスを拡張する。

    Args:
        error (ValidationError): jsonschemaの検証エラーである。

    Returns:
        Tuple[Any, ...]: YAML位置情報の検索に使用する設定パスである。

    Examples:
        >>> validator = Draft7Validator({"type": "integer"})
        >>> error = next(validator.iter_errors("x"))
        >>> _validation_error_path(error)
        ()
    """
    path: Tuple[Any, ...] = tuple(error.absolute_path)

    #
    # additionalPropertiesではjsonschemaのパスが親要素までのため未知キーを補完する。
    #
    if (
        error.validator == "additionalProperties"
        and isinstance(error.instance, dict)
        and isinstance(error.schema, dict)
    ):
        known_properties: set[str] = set(
            error.schema.get("properties", {})
        )
        unknown_properties: list[str] = sorted(
            key for key in error.instance if key not in known_properties
        )
        if len(unknown_properties) == 1:
            return path + (unknown_properties[0],)

    return path


def _find_nearest_location(
    path: Tuple[Any, ...],
    locations: Mapping[Tuple[Any, ...], SourceLocation],
) -> Optional[SourceLocation]:
    """設定パスに対応する最も近いYAML位置情報を取得する。

    Args:
        path (Tuple[Any, ...]): JSON Schema検証エラーの設定パスである。
        locations (Mapping[Tuple[Any, ...], SourceLocation]): 位置情報表である。

    Returns:
        Optional[SourceLocation]: 対応位置である。取得できない場合はNoneである。

    Examples:
        >>> locations = {("a",): SourceLocation(2, 1)}
        >>> _find_nearest_location(("a", "b"), locations).line
        2
    """
    #
    # 完全一致から親方向へ検索してrequired違反等でも可能な限り位置を示す。
    #
    candidate: Tuple[Any, ...] = path
    while candidate:
        location: Optional[SourceLocation] = locations.get(candidate)
        if location is not None:
            return location
        candidate = candidate[:-1]
    return None


def _format_configuration_path(path: Tuple[Any, ...]) -> str:
    """設定パスを利用者向けのドット区切り文字列へ変換する。

    Args:
        path (Tuple[Any, ...]): 設定キーまたは配列indexの並びである。

    Returns:
        str: ドット区切りの設定パスである。rootは``<root>``である。

    Examples:
        >>> _format_configuration_path(("taprio", "schedule", 0))
        'taprio.schedule.0'
    """
    if not path:
        return "<root>"
    path_text: str = ".".join(str(part) for part in path)
    return path_text


def _format_schema_validation_error(
    document: ConfigurationDocument,
    error: ValidationError,
) -> str:
    """JSON Schema検証エラーへYAML位置情報を付加する。

    Args:
        document (ConfigurationDocument): 検証対象YAML文書である。
        error (ValidationError): jsonschemaの検証エラーである。

    Returns:
        str: ファイル名, 行列, 設定パスおよびエラー内容である。

    Examples:
        >>> document = ConfigurationDocument(
        ...     pathlib.Path("sample.yaml"),
        ...     {"version": "one"},
        ...     {("version",): SourceLocation(1, 1)},
        ... )
        >>> validator = Draft7Validator(
        ...     {"properties": {"version": {"type": "integer"}}}
        ... )
        >>> error = next(validator.iter_errors(document.data))
        >>> "sample.yaml:1:1" in _format_schema_validation_error(document, error)
        True
    """
    error_path: Tuple[Any, ...] = _validation_error_path(error)
    location: Optional[SourceLocation] = _find_nearest_location(
        error_path,
        document.locations,
    )
    path_text: str = _format_configuration_path(error_path)
    prefix: str
    if location is not None:
        prefix = f"{document.path}:{location.line}:{location.column}"
    else:
        prefix = str(document.path)
    return f"{prefix}: {path_text}: {error.message}"


def validate_configuration_document(
    document: ConfigurationDocument,
    schema: Mapping[str, Any],
) -> None:
    """YAML設定文書をJSON Schema Draft 7で検証する。

    Args:
        document (ConfigurationDocument): 検証対象YAML文書である。
        schema (Mapping[str, Any]): Draft 7 Schemaである。

    Raises:
        ConfigurationError: 1件以上のSchema違反を検出した場合に送出する。

    Examples:
        >>> document = ConfigurationDocument(
        ...     pathlib.Path("sample.yaml"),
        ...     {"version": 1},
        ...     {("version",): SourceLocation(1, 1)},
        ... )
        >>> validate_configuration_document(
        ...     document,
        ...     {"type": "object", "required": ["version"]},
        ... )
    """
    validator: Draft7Validator = Draft7Validator(schema)
    errors: list[ValidationError] = list(
        validator.iter_errors(document.data)
    )
    if not errors:
        return

    #
    # 複数Schema違反をYAML上の位置順でまとめて通知して修正反復回数を減らす。
    #
    def error_sort_key(error: ValidationError) -> Tuple[int, int, str]:
        """SchemaエラーをYAML位置順に並べるキーを生成する。

        Args:
            error (ValidationError): 並べ替え対象の検証エラーである。

        Returns:
            Tuple[int, int, str]: 行番号, 列番号, 設定パスである。

        Examples:
            >>> validator = Draft7Validator({"type": "integer"})
            >>> error = next(validator.iter_errors("x"))
            >>> len(error_sort_key(error))
            3
        """
        error_path: Tuple[Any, ...] = _validation_error_path(error)
        location: Optional[SourceLocation] = _find_nearest_location(
            error_path,
            document.locations,
        )
        if location is None:
            return (
                sys.maxsize,
                sys.maxsize,
                _format_configuration_path(error_path),
            )
        return (
            location.line,
            location.column,
            _format_configuration_path(error_path),
        )

    sorted_errors: list[ValidationError] = sorted(
        errors,
        key=error_sort_key,
    )
    messages: list[str] = [
        _format_schema_validation_error(document, error)
        for error in sorted_errors
    ]
    raise ConfigurationError(
        "Configuration validation failed:\n" + "\n".join(messages)
    )


def load_and_validate_user_configuration(path_value: str) -> Dict[str, Any]:
    """利用者GCL設定を読み込みSchema検証済みmappingを返す。

    Args:
        path_value (str): 利用者GCL設定ファイルのパスである。

    Returns:
        Dict[str, Any]: Schema検証済み利用者設定である。

    Raises:
        ConfigurationError: 設定ファイルまたは内容に異常がある場合に送出する。
        SchemaResourceError: Schema資源に異常がある場合に送出する。

    Examples:
        >>> import tempfile
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     path = pathlib.Path(directory) / "setgcl.yaml"
        ...     _ = path.write_text(
        ...         "version: 1\\n"
        ...         "interface_groups:\\n"
        ...         "  - name: group-a\\n"
        ...         "    interfaces:\\n"
        ...         "      - name: tsnnic0\\n",
        ...         encoding="utf-8",
        ...     )
        ...     settings = load_and_validate_user_configuration(str(path))
        ...     settings["interface_groups"][0]["interfaces"][0]["name"]
        'tsnnic0'
    """
    document: ConfigurationDocument = load_configuration_document(path_value)
    schema: Dict[str, Any] = load_user_configuration_schema()
    validate_configuration_document(document, schema)
    settings: Dict[str, Any] = copy.deepcopy(document.data)
    return settings


def create_interface_group_default_settings() -> Dict[str, Any]:
    """1つのインターフェースグループへ適用する既定値を生成する。

    ``name``と``interfaces``は利用者指定を必須とするため含めない。

    Returns:
        Dict[str, Any]: インターフェースグループと同じ階層構造を持つ既定値である。

    Examples:
        >>> settings = create_interface_group_default_settings()
        >>> settings["taprio"]["schedule"][1]["interval_ns"]
        200000
        >>> "interfaces" in settings
        False
    """
    settings: Dict[str, Any] = {
        "taprio": {
            "base_time_ns": 0,
            "schedule": [
                {
                    "open_traffic_classes": [0, 1],
                    "interval_ns": 300000,
                },
                {
                    "open_traffic_classes": [0, 2, 3],
                    "interval_ns": 200000,
                },
                {
                    "open_traffic_classes": [0, 3],
                    "interval_ns": 500000,
                },
            ],
        },
        "execution": {
            "command_timeout_seconds": 5.0,
            "max_attempts": 3,
            "retry_interval_seconds": 1.0,
        },
    }
    return settings


def create_user_effective_settings(
    file_settings: Mapping[str, Any],
) -> Dict[str, Any]:
    """各インターフェースグループへ既定値を適用する。

    Args:
        file_settings (Mapping[str, Any]): Schema検証済み利用者設定である。

    Returns:
        Dict[str, Any]: グループごとに既定値と利用者値を統合した有効設定である。

    Raises:
        ConfigurationError: ``interface_groups``の構造が不正な場合に送出する。

    Examples:
        >>> settings = create_user_effective_settings({
        ...     "version": 1,
        ...     "interface_groups": [{
        ...         "name": "group-a",
        ...         "interfaces": [{"name": "tsnnic0"}],
        ...         "taprio": {"base_time_ns": 10},
        ...     }],
        ... })
        >>> settings["interface_groups"][0]["taprio"]["base_time_ns"]
        10
        >>> len(settings["interface_groups"][0]["taprio"]["schedule"])
        3
    """
    settings: Dict[str, Any] = copy.deepcopy(dict(file_settings))
    raw_groups: Sequence[Any] = _require_sequence(
        settings.get("interface_groups"),
        "interface_groups",
    )
    effective_groups: list[Dict[str, Any]] = []
    group_index: int
    raw_group: Any
    for group_index, raw_group in enumerate(raw_groups):
        group: Mapping[str, Any] = _require_mapping(
            raw_group,
            f"interface_groups.{group_index}",
        )
        effective_group: Dict[str, Any] = create_interface_group_default_settings()
        _deep_merge(effective_group, group)
        effective_groups.append(effective_group)
    settings["interface_groups"] = effective_groups
    return settings


def _require_mapping(
    value: Any,
    name: str,
) -> Mapping[str, Any]:
    """値がmappingであることを検証する。

    Args:
        value (Any): 検証対象値である。
        name (str): エラーメッセージへ表示する設定名である。

    Returns:
        Mapping[str, Any]: 検証済みmappingである。

    Raises:
        ConfigurationError: mappingではない場合に送出する。

    Examples:
        >>> _require_mapping({"a": 1}, "sample")["a"]
        1
    """
    if not isinstance(value, collections.abc.Mapping):
        raise ConfigurationError(f"{name} must be a mapping")
    mapping: Mapping[str, Any] = value
    return mapping


def _require_sequence(value: Any, name: str) -> Sequence[Any]:
    """値が文字列以外のsequenceであることを検証する。

    Args:
        value (Any): 検証対象値である。
        name (str): エラーメッセージへ表示する設定名である。

    Returns:
        Sequence[Any]: 検証済みsequenceである。

    Raises:
        ConfigurationError: sequenceではない場合に送出する。

    Examples:
        >>> list(_require_sequence([1, 2], "sample"))
        [1, 2]
    """
    if isinstance(value, (str, bytes)) or not isinstance(
        value,
        collections.abc.Sequence,
    ):
        raise ConfigurationError(f"{name} must be a sequence")
    sequence: Sequence[Any] = value
    return sequence


def _require_integer(value: Any, name: str) -> int:
    """値がboolではない整数であることを検証する。

    Args:
        value (Any): 検証対象値である。
        name (str): エラーメッセージへ表示する設定名である。

    Returns:
        int: 検証済み整数値である。

    Raises:
        ConfigurationError: 整数ではない場合に送出する。

    Examples:
        >>> _require_integer(3, "sample")
        3
    """
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigurationError(f"{name} must be an integer")
    integer_value: int = value
    return integer_value


def _require_number(value: Any, name: str) -> float:
    """値がboolではない数値であることを検証する。

    Args:
        value (Any): 検証対象値である。
        name (str): エラーメッセージへ表示する設定名である。

    Returns:
        float: 検証済み数値をfloatへ変換した値である。

    Raises:
        ConfigurationError: 数値ではない場合に送出する。

    Examples:
        >>> _require_number(3, "sample")
        3.0
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigurationError(f"{name} must be a number")
    number_value: float = float(value)
    return number_value


def _require_non_empty_string(value: Any, name: str) -> str:
    """値が空ではない文字列であることを検証する。

    Args:
        value (Any): 検証対象値である。
        name (str): エラーメッセージへ表示する設定名である。

    Returns:
        str: 検証済み文字列である。

    Raises:
        ConfigurationError: 空文字列または文字列以外の場合に送出する。

    Examples:
        >>> _require_non_empty_string("tsnnic0", "interface")
        'tsnnic0'
    """
    if not isinstance(value, str) or value == "":
        raise ConfigurationError(f"{name} must be a non-empty string")
    string_value: str = value
    return string_value


def _validate_taprio_settings(
    taprio: Mapping[str, Any],
    prefix: str,
) -> None:
    """1つのインターフェースグループのTAPRIO設定を意味検証する。

    Args:
        taprio (Mapping[str, Any]): 検証対象TAPRIO設定である。
        prefix (str): エラーメッセージへ付与する設定パスである。

    Raises:
        ConfigurationError: TAPRIO設定が意味制約に違反する場合に送出する。

    Examples:
        >>> _validate_taprio_settings(
        ...     create_interface_group_default_settings()["taprio"],
        ...     "interface_groups.0.taprio",
        ... )
    """
    base_time_ns: int = _require_integer(
        taprio.get("base_time_ns"),
        f"{prefix}.base_time_ns",
    )
    if base_time_ns < 0:
        raise ConfigurationError(f"{prefix}.base_time_ns must be at least 0")
    if base_time_ns > TAPRIO_BASE_TIME_MAX_NS:
        raise ConfigurationError(
            f"{prefix}.base_time_ns must be at most "
            f"{TAPRIO_BASE_TIME_MAX_NS}"
        )

    schedule: Sequence[Any] = _require_sequence(
        taprio.get("schedule"),
        f"{prefix}.schedule",
    )
    if len(schedule) < 1:
        raise ConfigurationError(
            f"{prefix}.schedule must contain at least one entry"
        )

    entry_index: int
    raw_entry: Any
    for entry_index, raw_entry in enumerate(schedule):
        entry_name: str = f"{prefix}.schedule.{entry_index}"
        entry: Mapping[str, Any] = _require_mapping(raw_entry, entry_name)
        traffic_classes: Sequence[Any] = _require_sequence(
            entry.get("open_traffic_classes"),
            f"{entry_name}.open_traffic_classes",
        )
        validated_classes: list[int] = []
        raw_traffic_class: Any
        for raw_traffic_class in traffic_classes:
            traffic_class: int = _require_integer(
                raw_traffic_class,
                f"{entry_name}.open_traffic_classes",
            )
            if traffic_class < 0:
                raise ConfigurationError(
                    f"{entry_name}.open_traffic_classes must contain values "
                    "greater than or equal to 0"
                )
            validated_classes.append(traffic_class)
        if len(validated_classes) != len(set(validated_classes)):
            raise ConfigurationError(
                f"{entry_name}.open_traffic_classes must not contain duplicates"
            )

        interval_ns: int = _require_integer(
            entry.get("interval_ns"),
            f"{entry_name}.interval_ns",
        )
        if interval_ns < 1:
            raise ConfigurationError(
                f"{entry_name}.interval_ns must be at least 1"
            )
        if interval_ns > TAPRIO_INTERVAL_MAX_NS:
            raise ConfigurationError(
                f"{entry_name}.interval_ns must be at most "
                f"{TAPRIO_INTERVAL_MAX_NS}"
            )


def _validate_execution_settings(
    execution: Mapping[str, Any],
    prefix: str,
) -> None:
    """1つのインターフェースグループの実行条件を意味検証する。

    Args:
        execution (Mapping[str, Any]): 検証対象実行条件である。
        prefix (str): エラーメッセージへ付与する設定パスである。

    Raises:
        ConfigurationError: 実行条件が意味制約に違反する場合に送出する。

    Examples:
        >>> _validate_execution_settings(
        ...     create_interface_group_default_settings()["execution"],
        ...     "interface_groups.0.execution",
        ... )
    """
    command_timeout_seconds: float = _require_number(
        execution.get("command_timeout_seconds"),
        f"{prefix}.command_timeout_seconds",
    )
    if command_timeout_seconds <= 0.0:
        raise ConfigurationError(
            f"{prefix}.command_timeout_seconds must be greater than 0"
        )

    max_attempts: int = _require_integer(
        execution.get("max_attempts"),
        f"{prefix}.max_attempts",
    )
    if max_attempts < 1:
        raise ConfigurationError(f"{prefix}.max_attempts must be at least 1")

    retry_interval_seconds: float = _require_number(
        execution.get("retry_interval_seconds"),
        f"{prefix}.retry_interval_seconds",
    )
    if retry_interval_seconds < 0.0:
        raise ConfigurationError(
            f"{prefix}.retry_interval_seconds must be at least 0"
        )


def validate_user_effective_settings(settings: Mapping[str, Any]) -> None:
    """利用者GCL有効設定を意味検証する。

    Args:
        settings (Mapping[str, Any]): グループごとの既定値統合後設定である。

    Raises:
        ConfigurationError: 利用者GCL設定が意味制約に違反する場合に送出する。

    Examples:
        >>> settings = create_user_effective_settings({
        ...     "version": 1,
        ...     "interface_groups": [{
        ...         "name": "group-a",
        ...         "interfaces": [{"name": "tsnnic0"}],
        ...     }],
        ... })
        >>> validate_user_effective_settings(settings)
    """
    version: int = _require_integer(settings.get("version"), "version")
    if version != 1:
        raise ConfigurationError("version must be 1")

    groups: Sequence[Any] = _require_sequence(
        settings.get("interface_groups"),
        "interface_groups",
    )
    if len(groups) < 1:
        raise ConfigurationError("interface_groups must contain at least one entry")

    group_names: set[str] = set()
    interface_names: set[str] = set()
    group_index: int
    raw_group: Any
    for group_index, raw_group in enumerate(groups):
        group_name_prefix: str = f"interface_groups.{group_index}"
        group: Mapping[str, Any] = _require_mapping(raw_group, group_name_prefix)
        group_name: str = _require_non_empty_string(
            group.get("name"),
            f"{group_name_prefix}.name",
        )
        if group_name in group_names:
            raise ConfigurationError(
                f"{group_name_prefix}.name duplicates interface group name {group_name}"
            )
        group_names.add(group_name)

        interfaces: Sequence[Any] = _require_sequence(
            group.get("interfaces"),
            f"{group_name_prefix}.interfaces",
        )
        if len(interfaces) < 1:
            raise ConfigurationError(
                f"{group_name_prefix}.interfaces must contain at least one entry"
            )

        interface_index: int
        raw_interface: Any
        for interface_index, raw_interface in enumerate(interfaces):
            interface_prefix: str = (
                f"{group_name_prefix}.interfaces.{interface_index}"
            )
            interface: Mapping[str, Any] = _require_mapping(
                raw_interface,
                interface_prefix,
            )
            interface_name: str = _require_non_empty_string(
                interface.get("name"),
                f"{interface_prefix}.name",
            )
            if interface_name in interface_names:
                raise ConfigurationError(
                    f"{interface_prefix}.name duplicates interface name {interface_name}"
                )
            interface_names.add(interface_name)

            has_device_profile: bool = "device_profile" in interface
            has_device_profile_file: bool = "device_profile_file" in interface
            if has_device_profile and has_device_profile_file:
                raise ConfigurationError(
                    f"{interface_prefix} must not specify both device_profile "
                    "and device_profile_file"
                )
            if has_device_profile:
                _require_non_empty_string(
                    interface.get("device_profile"),
                    f"{interface_prefix}.device_profile",
                )
            if has_device_profile_file:
                _require_non_empty_string(
                    interface.get("device_profile_file"),
                    f"{interface_prefix}.device_profile_file",
                )

        taprio: Mapping[str, Any] = _require_mapping(
            group.get("taprio"),
            f"{group_name_prefix}.taprio",
        )
        execution: Mapping[str, Any] = _require_mapping(
            group.get("execution"),
            f"{group_name_prefix}.execution",
        )
        _validate_taprio_settings(taprio, f"{group_name_prefix}.taprio")
        _validate_execution_settings(
            execution,
            f"{group_name_prefix}.execution",
        )


def _optional_non_empty_string(
    value: Any,
    name: str,
) -> Optional[str]:
    """省略可能な文字列を検証して返す。

    Args:
        value (Any): 検証対象値である。``None``は未指定を表す。
        name (str): エラーメッセージへ表示する設定名である。

    Returns:
        Optional[str]: 未指定の場合は``None``, 指定時は検証済み文字列である。

    Raises:
        ConfigurationError: 指定値が空文字列または文字列以外の場合に送出する。

    Examples:
        >>> _optional_non_empty_string(None, "sample") is None
        True
        >>> _optional_non_empty_string("profile", "sample")
        'profile'
    """
    if value is None:
        return None
    return _require_non_empty_string(value, name)


def _create_schedule_config(
    taprio: Mapping[str, Any],
    prefix: str,
) -> TaprioUserConfig:
    """検証済みTAPRIO mappingから不変モデルを生成する。

    Args:
        taprio (Mapping[str, Any]): 検証済みTAPRIO設定である。
        prefix (str): 設定パスである。

    Returns:
        TaprioUserConfig: 不変TAPRIO設定である。

    Examples:
        >>> config = _create_schedule_config(
        ...     create_interface_group_default_settings()["taprio"],
        ...     "interface_groups.0.taprio",
        ... )
        >>> len(config.schedule)
        3
    """
    raw_schedule: Sequence[Any] = _require_sequence(
        taprio["schedule"],
        f"{prefix}.schedule",
    )
    schedule_entries: list[ScheduleConfig] = []
    raw_entry: Any
    for raw_entry in raw_schedule:
        entry: Mapping[str, Any] = _require_mapping(
            raw_entry,
            f"{prefix}.schedule entry",
        )
        raw_traffic_classes: Sequence[Any] = _require_sequence(
            entry["open_traffic_classes"],
            f"{prefix}.schedule.open_traffic_classes",
        )
        traffic_classes: Tuple[int, ...] = tuple(
            _require_integer(
                value,
                f"{prefix}.schedule.open_traffic_classes",
            )
            for value in raw_traffic_classes
        )
        schedule_entries.append(
            ScheduleConfig(
                open_traffic_classes=traffic_classes,
                interval_ns=_require_integer(
                    entry["interval_ns"],
                    f"{prefix}.schedule.interval_ns",
                ),
            )
        )
    config: TaprioUserConfig = TaprioUserConfig(
        base_time_ns=_require_integer(
            taprio["base_time_ns"],
            f"{prefix}.base_time_ns",
        ),
        schedule=tuple(schedule_entries),
    )
    return config


def _create_execution_config(
    execution: Mapping[str, Any],
    prefix: str,
) -> ExecutionConfig:
    """検証済み実行条件mappingから不変モデルを生成する。

    Args:
        execution (Mapping[str, Any]): 検証済み実行条件である。
        prefix (str): 設定パスである。

    Returns:
        ExecutionConfig: 不変実行条件である。

    Examples:
        >>> config = _create_execution_config(
        ...     create_interface_group_default_settings()["execution"],
        ...     "interface_groups.0.execution",
        ... )
        >>> config.max_attempts
        3
    """
    config: ExecutionConfig = ExecutionConfig(
        command_timeout_seconds=_require_number(
            execution["command_timeout_seconds"],
            f"{prefix}.command_timeout_seconds",
        ),
        max_attempts=_require_integer(
            execution["max_attempts"],
            f"{prefix}.max_attempts",
        ),
        retry_interval_seconds=_require_number(
            execution["retry_interval_seconds"],
            f"{prefix}.retry_interval_seconds",
        ),
    )
    return config


def create_user_config(file_settings: Mapping[str, Any]) -> UserConfig:
    """利用者GCL設定から不変``UserConfig``を生成する。

    Args:
        file_settings (Mapping[str, Any]): Schema検証済み利用者設定である。

    Returns:
        UserConfig: 既定値統合および意味検証済み設定である。

    Raises:
        ConfigurationError: 有効設定が意味制約に違反する場合に送出する。

    Examples:
        >>> config = create_user_config({
        ...     "version": 1,
        ...     "interface_groups": [{
        ...         "name": "group-a",
        ...         "interfaces": [{"name": "tsnnic0"}],
        ...     }],
        ... })
        >>> config.interface_groups[0].execution.max_attempts
        3
    """
    settings: Dict[str, Any] = create_user_effective_settings(file_settings)
    validate_user_effective_settings(settings)
    raw_groups: Sequence[Any] = _require_sequence(
        settings["interface_groups"],
        "interface_groups",
    )
    interface_groups: list[InterfaceGroupConfig] = []
    group_index: int
    raw_group: Any
    for group_index, raw_group in enumerate(raw_groups):
        group_prefix: str = f"interface_groups.{group_index}"
        group: Mapping[str, Any] = _require_mapping(raw_group, group_prefix)
        raw_interfaces: Sequence[Any] = _require_sequence(
            group["interfaces"],
            f"{group_prefix}.interfaces",
        )
        interfaces: list[InterfaceConfig] = []
        interface_index: int
        raw_interface: Any
        for interface_index, raw_interface in enumerate(raw_interfaces):
            interface_prefix: str = f"{group_prefix}.interfaces.{interface_index}"
            interface: Mapping[str, Any] = _require_mapping(
                raw_interface,
                interface_prefix,
            )
            interfaces.append(
                InterfaceConfig(
                    name=_require_non_empty_string(
                        interface["name"],
                        f"{interface_prefix}.name",
                    ),
                    device_profile=_optional_non_empty_string(
                        interface.get("device_profile"),
                        f"{interface_prefix}.device_profile",
                    ),
                    device_profile_file=_optional_non_empty_string(
                        interface.get("device_profile_file"),
                        f"{interface_prefix}.device_profile_file",
                    ),
                )
            )

        taprio: Mapping[str, Any] = _require_mapping(
            group["taprio"],
            f"{group_prefix}.taprio",
        )
        execution: Mapping[str, Any] = _require_mapping(
            group["execution"],
            f"{group_prefix}.execution",
        )
        interface_groups.append(
            InterfaceGroupConfig(
                name=_require_non_empty_string(
                    group["name"],
                    f"{group_prefix}.name",
                ),
                interfaces=tuple(interfaces),
                taprio=_create_schedule_config(
                    taprio,
                    f"{group_prefix}.taprio",
                ),
                execution=_create_execution_config(
                    execution,
                    f"{group_prefix}.execution",
                ),
            )
        )

    user_config: UserConfig = UserConfig(
        version=_require_integer(settings["version"], "version"),
        interface_groups=tuple(interface_groups),
    )
    return user_config


def load_and_validate_device_profile(path_value: str) -> Dict[str, Any]:
    """NICデバイスプロファイルを読み込みSchema検証済みmappingを返す。

    Args:
        path_value (str): NICデバイスプロファイルファイルのパスである。

    Returns:
        Dict[str, Any]: Schema検証済みNICデバイスプロファイルである。

    Raises:
        ConfigurationError: profileファイルまたは内容に異常がある場合に送出する。
        SchemaResourceError: Schema資源に異常がある場合に送出する。

    Examples:
        >>> import tempfile
        >>> profile_data = {
        ...     "version": 1,
        ...     "device": {"name": "test", "vendor": "Test", "model": "Test NIC"},
        ...     "taprio": {
        ...         "num_tc": 1,
        ...         "map": [0] * 16,
        ...         "queues": [{"count": 1, "offset": 0}],
        ...         "flags": 2,
        ...     },
        ...     "stab": {
        ...         "mtu": 1500, "tsize": 128, "overhead": 0, "linklayer": "ethernet"
        ...     },
        ... }
        >>> profile_text = json.dumps(profile_data)
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     path = pathlib.Path(directory) / "profile.yaml"
        ...     _ = path.write_text(profile_text, encoding="utf-8")
        ...     settings = load_and_validate_device_profile(str(path))
        ...     settings["device"]["name"]
        'test'
    """
    document: ConfigurationDocument = load_configuration_document(path_value)
    schema: Dict[str, Any] = load_device_profile_schema()
    validate_configuration_document(document, schema)
    settings: Dict[str, Any] = copy.deepcopy(document.data)
    return settings


def _queue_ranges_overlap(
    first: QueueConfig,
    second: QueueConfig,
) -> bool:
    """2つのqueue範囲が重複することを判定する。

    Args:
        first (QueueConfig): 1つ目のqueue範囲である。
        second (QueueConfig): 2つ目のqueue範囲である。

    Returns:
        bool: 1つ以上のqueue番号を共有する場合はTrueである。

    Examples:
        >>> _queue_ranges_overlap(QueueConfig(2, 0), QueueConfig(1, 1))
        True
        >>> _queue_ranges_overlap(QueueConfig(1, 0), QueueConfig(1, 1))
        False
    """
    first_end: int = first.offset + first.count
    second_end: int = second.offset + second.count
    overlaps: bool = max(first.offset, second.offset) < min(
        first_end,
        second_end,
    )
    return overlaps


def validate_device_profile_settings(settings: Mapping[str, Any]) -> None:
    """NICデバイスプロファイルを意味検証する。

    Args:
        settings (Mapping[str, Any]): Schema検証済みprofile設定である。

    Raises:
        ConfigurationError: profile設定が意味制約に違反する場合に送出する。

    Examples:
        >>> profile = {
        ...     "version": 1,
        ...     "device": {"name": "test", "vendor": "Test", "model": "Test NIC"},
        ...     "taprio": {
        ...         "num_tc": 1,
        ...         "map": [0] * 16,
        ...         "queues": [{"count": 1, "offset": 0}],
        ...         "flags": 2,
        ...     },
        ...     "stab": {"mtu": 1500, "tsize": 128, "overhead": 0, "linklayer": "ethernet"},
        ... }
        >>> validate_device_profile_settings(profile)
    """
    version: int = _require_integer(settings.get("version"), "version")
    if version != 1:
        raise ConfigurationError("version must be 1")

    device: Mapping[str, Any] = _require_mapping(
        settings.get("device"),
        "device",
    )
    _require_non_empty_string(device.get("name"), "device.name")
    _require_non_empty_string(device.get("vendor"), "device.vendor")
    _require_non_empty_string(device.get("model"), "device.model")

    taprio: Mapping[str, Any] = _require_mapping(
        settings.get("taprio"),
        "taprio",
    )
    num_tc: int = _require_integer(taprio.get("num_tc"), "taprio.num_tc")
    if num_tc < 1 or num_tc > 16:
        raise ConfigurationError("taprio.num_tc must be between 1 and 16")

    raw_priority_map: Sequence[Any] = _require_sequence(
        taprio.get("map"),
        "taprio.map",
    )
    if len(raw_priority_map) != 16:
        raise ConfigurationError("taprio.map must contain exactly 16 values")

    raw_priority: Any
    for raw_priority in raw_priority_map:
        priority: int = _require_integer(raw_priority, "taprio.map")
        if priority < 0 or priority >= num_tc:
            raise ConfigurationError(
                f"taprio.map values must be between 0 and {num_tc - 1}"
            )

    raw_queues: Sequence[Any] = _require_sequence(
        taprio.get("queues"),
        "taprio.queues",
    )
    if len(raw_queues) != num_tc:
        raise ConfigurationError(
            "taprio.queues entry count must match taprio.num_tc"
        )

    queues: list[QueueConfig] = []
    queue_index: int
    raw_queue: Any
    for queue_index, raw_queue in enumerate(raw_queues):
        queue_name: str = f"taprio.queues.{queue_index}"
        queue: Mapping[str, Any] = _require_mapping(raw_queue, queue_name)
        count: int = _require_integer(queue.get("count"), f"{queue_name}.count")
        offset: int = _require_integer(
            queue.get("offset"),
            f"{queue_name}.offset",
        )
        if count < 1:
            raise ConfigurationError(f"{queue_name}.count must be at least 1")
        if offset < 0:
            raise ConfigurationError(f"{queue_name}.offset must be at least 0")
        queues.append(QueueConfig(count=count, offset=offset))

    first_index: int
    second_index: int
    for first_index in range(len(queues)):
        for second_index in range(first_index + 1, len(queues)):
            if _queue_ranges_overlap(
                queues[first_index],
                queues[second_index],
            ):
                raise ConfigurationError(
                    "taprio.queues ranges must not overlap: "
                    f"entries {first_index} and {second_index}"
                )

    flags: int = _require_integer(taprio.get("flags"), "taprio.flags")
    if flags != 2:
        raise ConfigurationError("taprio.flags must be 2 for version 1")

    stab: Mapping[str, Any] = _require_mapping(settings.get("stab"), "stab")
    mtu: int = _require_integer(stab.get("mtu"), "stab.mtu")
    tsize: int = _require_integer(stab.get("tsize"), "stab.tsize")
    _require_integer(stab.get("overhead"), "stab.overhead")
    linklayer: str = _require_non_empty_string(
        stab.get("linklayer"),
        "stab.linklayer",
    )
    if mtu < 1:
        raise ConfigurationError("stab.mtu must be at least 1")
    if tsize < 1:
        raise ConfigurationError("stab.tsize must be at least 1")
    if linklayer != "ethernet":
        raise ConfigurationError(
            "stab.linklayer must be ethernet for version 1"
        )


def create_device_profile(settings: Mapping[str, Any]) -> DeviceProfile:
    """NICデバイスプロファイルmappingから不変モデルを生成する。

    Args:
        settings (Mapping[str, Any]): Schema検証済みprofile設定である。

    Returns:
        DeviceProfile: 意味検証済みNICデバイスプロファイルである。

    Raises:
        ConfigurationError: profile設定が意味制約に違反する場合に送出する。

    Examples:
        >>> profile = {
        ...     "version": 1,
        ...     "device": {"name": "test", "vendor": "Test", "model": "Test NIC"},
        ...     "taprio": {
        ...         "num_tc": 1,
        ...         "map": [0] * 16,
        ...         "queues": [{"count": 1, "offset": 0}],
        ...         "flags": 2,
        ...     },
        ...     "stab": {"mtu": 1500, "tsize": 128, "overhead": 0, "linklayer": "ethernet"},
        ... }
        >>> create_device_profile(profile).device.name
        'test'
    """
    validate_device_profile_settings(settings)
    device: Mapping[str, Any] = _require_mapping(settings["device"], "device")
    taprio: Mapping[str, Any] = _require_mapping(settings["taprio"], "taprio")
    stab: Mapping[str, Any] = _require_mapping(settings["stab"], "stab")
    raw_queues: Sequence[Any] = _require_sequence(
        taprio["queues"],
        "taprio.queues",
    )
    queues: Tuple[QueueConfig, ...] = tuple(
        QueueConfig(
            count=_require_integer(
                _require_mapping(raw_queue, "taprio.queues entry")["count"],
                "taprio.queues.count",
            ),
            offset=_require_integer(
                _require_mapping(raw_queue, "taprio.queues entry")["offset"],
                "taprio.queues.offset",
            ),
        )
        for raw_queue in raw_queues
    )
    raw_priority_map: Sequence[Any] = _require_sequence(
        taprio["map"],
        "taprio.map",
    )
    priority_map: Tuple[int, ...] = tuple(
        _require_integer(value, "taprio.map")
        for value in raw_priority_map
    )

    profile: DeviceProfile = DeviceProfile(
        version=_require_integer(settings["version"], "version"),
        device=DeviceIdentity(
            name=_require_non_empty_string(device["name"], "device.name"),
            vendor=_require_non_empty_string(device["vendor"], "device.vendor"),
            model=_require_non_empty_string(device["model"], "device.model"),
        ),
        taprio=TaprioDeviceProfile(
            num_tc=_require_integer(taprio["num_tc"], "taprio.num_tc"),
            priority_map=priority_map,
            queues=queues,
            flags=_require_integer(taprio["flags"], "taprio.flags"),
        ),
        stab=StabProfile(
            mtu=_require_integer(stab["mtu"], "stab.mtu"),
            tsize=_require_integer(stab["tsize"], "stab.tsize"),
            overhead=_require_integer(stab["overhead"], "stab.overhead"),
            linklayer=_require_non_empty_string(
                stab["linklayer"],
                "stab.linklayer",
            ),
        ),
    )
    return profile


def load_device_profile_file(path_value: str) -> DeviceProfile:
    """利用者指定NICデバイスプロファイルファイルを読み込む。

    Args:
        path_value (str): 利用者指定profileファイルのパスである。

    Returns:
        DeviceProfile: 検証済みNICデバイスプロファイルである。

    Raises:
        ConfigurationError: profileファイルまたは内容に異常がある場合に送出する。
        SchemaResourceError: Schema資源に異常がある場合に送出する。

    Examples:
        >>> import tempfile
        >>> profile_data = {
        ...     "version": 1,
        ...     "device": {"name": "test", "vendor": "Test", "model": "Test NIC"},
        ...     "taprio": {
        ...         "num_tc": 1,
        ...         "map": [0] * 16,
        ...         "queues": [{"count": 1, "offset": 0}],
        ...         "flags": 2,
        ...     },
        ...     "stab": {
        ...         "mtu": 1500, "tsize": 128, "overhead": 0, "linklayer": "ethernet"
        ...     },
        ... }
        >>> with tempfile.TemporaryDirectory() as directory:
        ...     path = pathlib.Path(directory) / "profile.yaml"
        ...     _ = path.write_text(json.dumps(profile_data), encoding="utf-8")
        ...     profile = load_device_profile_file(str(path))
        ...     profile.device.name
        'test'
    """
    settings: Dict[str, Any] = load_and_validate_device_profile(path_value)
    profile: DeviceProfile = create_device_profile(settings)
    return profile


def load_builtin_device_profile(profile_name: str) -> DeviceProfile:
    """パッケージ提供NICデバイスプロファイルを読み込む。

    Args:
        profile_name (str): 標準NICデバイスプロファイル名である。

    Returns:
        DeviceProfile: 検証済み標準NICデバイスプロファイルである。

    Raises:
        ConfigurationError: 未知の標準profile名を指定した場合に送出する。
        SchemaResourceError: Schema資源に異常がある場合に送出する。
        DeviceProfileResourceError: 既知の標準profile資源に異常がある場合に送出する。

    Examples:
        >>> get_builtin_device_profile_path("intel-i225-lm").name
        'intel-i225-lm.yaml'
    """
    profile_path: pathlib.Path = get_builtin_device_profile_path(profile_name)
    try:
        profile: DeviceProfile = load_device_profile_file(str(profile_path))
    except ConfigurationError as exc:
        raise DeviceProfileResourceError(
            f"Invalid built-in device profile {profile_path}: {exc}"
        ) from exc
    return profile


def select_interface_configs(
    user_config: UserConfig,
    interface_name: Optional[str],
) -> Tuple[Tuple[InterfaceGroupConfig, InterfaceConfig], ...]:
    """利用者設定からGCL適用対象NICを設定記載順で選択する。

    Args:
        user_config (UserConfig): 意味検証済み利用者GCL設定である。
        interface_name (Optional[str]): 対象を1 NICへ限定する場合のNIC名である。
            ``None``の場合は全NICを対象とする。

    Returns:
        Tuple[Tuple[InterfaceGroupConfig, InterfaceConfig], ...]: 対象NICと
        所属グループの組である。

    Raises:
        ConfigurationError: 指定NICが存在しない場合または重複する場合に送出する。

    Examples:
        >>> user = UserConfig(
        ...     1,
        ...     (InterfaceGroupConfig(
        ...         "group-a",
        ...         (InterfaceConfig("tsnnic0", None, None),),
        ...         TaprioUserConfig(0, (ScheduleConfig((0, 1), 1000),)),
        ...         ExecutionConfig(5.0, 3, 1.0),
        ...     ),),
        ... )
        >>> select_interface_configs(user, "tsnnic0")[0][1].name
        'tsnnic0'
    """
    selected: list[Tuple[InterfaceGroupConfig, InterfaceConfig]] = []
    interface_group: InterfaceGroupConfig
    for interface_group in user_config.interface_groups:
        interface_config: InterfaceConfig
        for interface_config in interface_group.interfaces:
            if interface_name is None or interface_config.name == interface_name:
                selected.append((interface_group, interface_config))

    if interface_name is not None and len(selected) == 0:
        raise ConfigurationError(
            f"Interface {interface_name} is not defined in interface_groups"
        )
    if interface_name is not None and len(selected) > 1:
        raise ConfigurationError(
            f"Interface {interface_name} is defined more than once"
        )
    return tuple(selected)


def resolve_device_profile(interface_config: InterfaceConfig) -> DeviceProfile:
    """NIC設定から使用するNICデバイスプロファイルを解決する。

    Args:
        interface_config (InterfaceConfig): profile選択情報を持つNIC設定である。

    Returns:
        DeviceProfile: 読込および検証済みNICデバイスプロファイルである。

    Raises:
        ConfigurationError: profile指定が不正な場合に送出する。
        SchemaResourceError: Schema資源に異常がある場合に送出する。
        DeviceProfileResourceError: 標準profile資源に異常がある場合に送出する。

    Examples:
        >>> invalid = InterfaceConfig("tsnnic0", "profile-a", "/tmp/profile.yaml")
        >>> resolve_device_profile(invalid)
        Traceback (most recent call last):
        ...
        setgcl.configuration.ConfigurationError: Interface tsnnic0 must not specify both device_profile and device_profile_file
    """
    if (
        interface_config.device_profile is not None
        and interface_config.device_profile_file is not None
    ):
        raise ConfigurationError(
            f"Interface {interface_config.name} must not specify both "
            "device_profile and device_profile_file"
        )
    if interface_config.device_profile_file is not None:
        return load_device_profile_file(interface_config.device_profile_file)
    if interface_config.device_profile is not None:
        return load_builtin_device_profile(interface_config.device_profile)
    return load_builtin_device_profile(DEFAULT_DEVICE_PROFILE_NAME)


def validate_configuration_compatibility(
    interface_group: InterfaceGroupConfig,
    device_profile: DeviceProfile,
) -> None:
    """インターフェースグループとNICデバイスプロファイルの相関を検証する。

    Args:
        interface_group (InterfaceGroupConfig): 対象NICが属するグループ設定である。
        device_profile (DeviceProfile): 意味検証済みNICデバイスプロファイルである。

    Raises:
        ConfigurationError: Traffic Classまたはcycle-timeがTAPRIOの範囲外の場合に
            送出する。

    Examples:
        >>> group = InterfaceGroupConfig(
        ...     "group-a",
        ...     (InterfaceConfig("tsnnic0", None, None),),
        ...     TaprioUserConfig(0, (ScheduleConfig((0, 1), 1000),)),
        ...     ExecutionConfig(5.0, 3, 1.0),
        ... )
        >>> profile = DeviceProfile(
        ...     1,
        ...     DeviceIdentity("test", "Test", "Test NIC"),
        ...     TaprioDeviceProfile(
        ...         2,
        ...         (1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1),
        ...         (QueueConfig(1, 0), QueueConfig(1, 1)),
        ...         2,
        ...     ),
        ...     StabProfile(2048, 128, 24, "ethernet"),
        ... )
        >>> validate_configuration_compatibility(group, profile)
    """
    cycle_time_ns: int = sum(
        entry.interval_ns
        for entry in interface_group.taprio.schedule
    )
    if cycle_time_ns > TAPRIO_CYCLE_TIME_MAX_NS:
        raise ConfigurationError(
            f"interface group {interface_group.name} cycle-time must be at most "
            f"{TAPRIO_CYCLE_TIME_MAX_NS} ns, but calculated value is "
            f"{cycle_time_ns} ns"
        )

    entry_index: int
    entry: ScheduleConfig
    for entry_index, entry in enumerate(interface_group.taprio.schedule):
        traffic_class: int
        for traffic_class in entry.open_traffic_classes:
            if traffic_class >= device_profile.taprio.num_tc:
                raise ConfigurationError(
                    f"interface group {interface_group.name} taprio.schedule."
                    f"{entry_index}.open_traffic_classes contains Traffic Class "
                    f"{traffic_class}, but device profile "
                    f"{device_profile.device.name} supports values from 0 to "
                    f"{device_profile.taprio.num_tc - 1}"
                )


def create_resolved_config(
    interface_group: InterfaceGroupConfig,
    interface_config: InterfaceConfig,
    device_profile: DeviceProfile,
) -> ResolvedConfig:
    """1 NIC分の実行用設定を生成する。

    Args:
        interface_group (InterfaceGroupConfig): 対象NICが属するグループ設定である。
        interface_config (InterfaceConfig): 対象NIC設定である。
        device_profile (DeviceProfile): 対象NIC用デバイスプロファイルである。

    Returns:
        ResolvedConfig: gate maskとcycle-timeを含む最終実行設定である。

    Raises:
        ConfigurationError: グループ設定とprofileが相関制約に違反する場合に送出する。

    Examples:
        >>> interface = InterfaceConfig("tsnnic0", None, None)
        >>> group = InterfaceGroupConfig(
        ...     "group-a",
        ...     (interface,),
        ...     TaprioUserConfig(0, (ScheduleConfig((0, 2, 3), 1000),)),
        ...     ExecutionConfig(5.0, 3, 1.0),
        ... )
        >>> profile = DeviceProfile(
        ...     1,
        ...     DeviceIdentity("test", "Test", "Test NIC"),
        ...     TaprioDeviceProfile(
        ...         4,
        ...         (3, 3, 3, 3, 2, 1, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3),
        ...         (QueueConfig(1, 0), QueueConfig(1, 1), QueueConfig(1, 2), QueueConfig(1, 3)),
        ...         2,
        ...     ),
        ...     StabProfile(2048, 128, 24, "ethernet"),
        ... )
        >>> resolved = create_resolved_config(group, interface, profile)
        >>> resolved.taprio.schedule[0].gate_mask
        13
    """
    validate_configuration_compatibility(interface_group, device_profile)

    resolved_schedule: Tuple[ResolvedScheduleEntry, ...] = tuple(
        ResolvedScheduleEntry(
            open_traffic_classes=entry.open_traffic_classes,
            gate_mask=sum(
                2 ** traffic_class
                for traffic_class in entry.open_traffic_classes
            ),
            interval_ns=entry.interval_ns,
        )
        for entry in interface_group.taprio.schedule
    )
    cycle_time_ns: int = sum(
        entry.interval_ns
        for entry in interface_group.taprio.schedule
    )

    resolved_config: ResolvedConfig = ResolvedConfig(
        interface=interface_config.name,
        device=device_profile.device,
        taprio=ResolvedTaprioConfig(
            base_time_ns=interface_group.taprio.base_time_ns,
            cycle_time_ns=cycle_time_ns,
            num_tc=device_profile.taprio.num_tc,
            priority_map=device_profile.taprio.priority_map,
            queues=device_profile.taprio.queues,
            schedule=resolved_schedule,
            flags=device_profile.taprio.flags,
        ),
        stab=device_profile.stab,
        execution=interface_group.execution,
    )
    return resolved_config


def create_resolved_configs(
    user_config: UserConfig,
    interface_name: Optional[str],
) -> Tuple[ResolvedConfig, ...]:
    """対象NICごとのprofileを解決して実行用設定を記載順で生成する。

    Args:
        user_config (UserConfig): 意味検証済み利用者GCL設定である。
        interface_name (Optional[str]): 対象を1 NICへ限定する場合のNIC名である。
            ``None``の場合は全NICを対象とする。

    Returns:
        Tuple[ResolvedConfig, ...]: 設定ファイル記載順の1 NIC単位実行設定である。

    Raises:
        ConfigurationError: 対象NIC選択, profileまたは相関検証に異常がある場合に送出する。
        SchemaResourceError: Schema資源に異常がある場合に送出する。
        DeviceProfileResourceError: 標準profile資源に異常がある場合に送出する。

    Examples:
        >>> user = UserConfig(
        ...     1,
        ...     (InterfaceGroupConfig(
        ...         "group-a",
        ...         (InterfaceConfig("tsnnic0", None, None),),
        ...         TaprioUserConfig(0, (ScheduleConfig((0, 1), 1000),)),
        ...         ExecutionConfig(5.0, 3, 1.0),
        ...     ),),
        ... )
        >>> select_interface_configs(user, None)[0][1].name
        'tsnnic0'
    """
    selected: Tuple[Tuple[InterfaceGroupConfig, InterfaceConfig], ...] = (
        select_interface_configs(user_config, interface_name)
    )
    resolved_configs: list[ResolvedConfig] = []
    interface_group: InterfaceGroupConfig
    interface_config: InterfaceConfig
    for interface_group, interface_config in selected:
        device_profile: DeviceProfile = resolve_device_profile(interface_config)
        resolved_configs.append(
            create_resolved_config(
                interface_group,
                interface_config,
                device_profile,
            )
        )
    return tuple(resolved_configs)
