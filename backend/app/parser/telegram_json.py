from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Set, Tuple

from app.models.message import RawParseResult
from app.parser.base import BaseChatParser, ChatParserError


class TelegramDesktopJsonParser(BaseChatParser):
    """Parses one or multiple Telegram Desktop JSON export files."""

    source_format = "telegram_json"

    def parse_files(self, files: List[Tuple[str, bytes]]) -> RawParseResult:
        if not files:
            raise ChatParserError("Не передано ни одного JSON-файла для импорта.")

        merged_messages: List[Dict[str, Any]] = []
        seen_message_ids: Set[str] = set()
        warnings: List[str] = []

        chat_ids: Set[str] = set()
        chat_name: str = ""
        chat_type: str = "personal_chat"
        primary_chat_id: str = ""

        for filename, content in files:
            try:
                decoded = content.decode("utf-8-sig")
                data = json.loads(decoded)
            except UnicodeDecodeError as exc:
                raise ChatParserError(
                    f"Файл '{filename}' имеет неподдерживаемую кодировку (ожидается UTF-8): {exc}"
                ) from exc
            except json.JSONDecodeError as exc:
                raise ChatParserError(
                    f"Файл '{filename}' не является корректным JSON: {exc}"
                ) from exc

            if not isinstance(data, dict):
                raise ChatParserError(
                    f"Файл '{filename}' имеет некорректную корневую структуру (ожидается JSON-объект)."
                )

            chat_obj = self._extract_chat_object(data, filename, warnings)
            cid = str(chat_obj.get("id") or "").strip()
            cname = str(chat_obj.get("name") or "").strip() or filename.rsplit(".", 1)[0]
            ctype = str(chat_obj.get("type") or "personal_chat").strip()
            raw_msgs = chat_obj.get("messages")

            if not isinstance(raw_msgs, list):
                raise ChatParserError(
                    f"В файле '{filename}' отсутствует список 'messages'."
                )

            if not cid:
                cid = "tg_" + hashlib.sha1(cname.encode("utf-8")).hexdigest()[:12]

            chat_ids.add(cid)
            if not primary_chat_id:
                primary_chat_id = cid
                chat_name = cname
                chat_type = ctype

            for idx, item in enumerate(raw_msgs):
                if not isinstance(item, dict):
                    warnings.append(
                        f"{filename}: запись #{idx} пропущена (ожидался объект сообщения)."
                    )
                    continue

                msg_id = item.get("id")
                if msg_id is None:
                    dedup_key = f"anon:{filename}:{idx}"
                else:
                    dedup_key = f"{cid}:{msg_id}"

                if dedup_key in seen_message_ids:
                    continue
                seen_message_ids.add(dedup_key)
                merged_messages.append(item)

        if len(chat_ids) > 1:
            warnings.append(
                f"Объединено несколько файлов с разными идентификаторами чата ({len(chat_ids)}); "
                f"использован основной чат '{chat_name}' ({primary_chat_id})."
            )

        return RawParseResult(
            chat_id=primary_chat_id or "tg_chat",
            chat_name=chat_name or "Telegram Chat",
            chat_type=chat_type,
            source_format=self.source_format,
            messages=merged_messages,
            warnings=warnings,
        )

    @staticmethod
    def _extract_chat_object(
        data: Dict[str, Any], filename: str, warnings: List[str]
    ) -> Dict[str, Any]:
        # Standard single-chat export: {"name": ..., "type": ..., "id": ..., "messages": [...]}
        if "messages" in data:
            return data

        # Full account export wrapper: {"chats": {"list": [...]}}
        chats_block = data.get("chats")
        if isinstance(chats_block, dict) and isinstance(chats_block.get("list"), list):
            chats_list = [c for c in chats_block["list"] if isinstance(c, dict) and isinstance(c.get("messages"), list)]
            if not chats_list:
                raise ChatParserError(
                    f"В файле '{filename}' найден полный экспорт аккаунта, но переписки с сообщениями отсутствуют."
                )
            if len(chats_list) > 1:
                warnings.append(
                    f"'{filename}': обнаружен полный экспорт аккаунта ({len(chats_list)} чатов), "
                    f"выбран первый чат '{chats_list[0].get('name', 'Unnamed')}'."
                )
            return chats_list[0]

        raise ChatParserError(
            f"Не удалось определить формат экспорта Telegram в файле '{filename}'. Ожидается поле 'messages'."
        )
