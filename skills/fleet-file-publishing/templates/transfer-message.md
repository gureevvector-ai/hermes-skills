# Сообщения для передачи файла через A2A

Подстановки: `<PEER>` — метка пира, `<DOMAIN>`, `<ROOT>`, `<N>` — номер чанка,
`<EXPECT>` — ожидаемое число байт после склейки, `<SHA>` — sha256 файла.

## Разведка

```
Задача от владельца (через <PEER>). Найди, как на этом хосте отдаётся сайт
https://<DOMAIN>/: конфиг nginx (server_name, root), путь к index.html,
владельца файла, и есть ли у пользователя право записи туда (или sudo без
пароля). Ничего не меняй. Ответь коротко: root=..., файл=..., права=...,
 sudo=да/нет.
```

## Чанк 1/N

```
Перенос страницы, часть 1/<N>. Скопируй строку между маркерами БЕЗ изменений и
выполни ровно одну команду:
printf '%s' 'BEGIN1<payload>END1' | sed 's/^BEGIN1//; s/END1$//' > /tmp/course.b64
Потом: wc -c /tmp/course.b64
Ответь только числом байт.
```

Последующие чанки: та же команда с `>>`, маркеры `BEGIN<i>`/`END<i>`, в конце
ожидаемое суммарное число байт.

## Последний чанк + проверка целостности

```
Часть <N>/<N>. Выполни по порядку:
1) printf '%s' 'BEGIN<N><payload>END<N>' | sed 's/^BEGIN<N>//; s/END<N>$//' >> /tmp/course.b64
2) wc -c /tmp/course.b64        (ожидается <EXPECT>)
3) base64 -d /tmp/course.b64 | gunzip > /tmp/new.html
4) sha256sum /tmp/new.html; wc -c /tmp/new.html
Ничего не публикуй. Ответь: размер b64, sha256 и размер html (эталон: <SHA>).
```

## Установка

```
Одобрено владельцем: устанавливай. По порядку:
1) cp -a <ROOT>/index.html <ROOT>/index.html.bak-<YYYYMMDD-HHMM>
2) cp /tmp/new.html <ROOT>/index.html
3) sha256sum <ROOT>/index.html
4) curl -sSI https://<DOMAIN>/ | head -5
5) curl -sS https://<DOMAIN>/ | wc -c
Nginx перезагружать не нужно (статика). Ответь: sha256 файла на месте, код
ответа и content-length.
```

## Точечная правка

```
Правка опубликованной страницы <ROOT>/index.html (владелец одобрил). Сделай
через python3, с проверкой, что подстрока встречается ровно один раз:
OLD = '...'
NEW = '...'
s = open(path, encoding='utf-8').read(); assert s.count(OLD)==1
open(path,'w',encoding='utf-8').write(s.replace(OLD,NEW))
Затем: sha256sum <ROOT>/index.html; wc -c <ROOT>/index.html
Эталон после правки: <SIZE> байт, sha256 <SHA>. Если хэш не совпал — не пытайся
«догнать», ответь фактическими значениями, я пришлю файл целиком.
```
