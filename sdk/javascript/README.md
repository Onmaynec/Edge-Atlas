# EdgeAtlas SDK — JavaScript

SDK для локальных JSONL-корпусов, независимых от исходного репозитория. Поддерживает схемы 0.1.0–0.7.0; Node.js 20+. Никаких зависимостей, сетевых запросов или выполнения входных данных.

```js
import {Dataset} from 'edgeatlas-sdk';
const dataset = await Dataset.open('download');
for await (const c of dataset.iterCases({operation:'encoding.base64_decode'})) {
  console.log(c.id);
}
```

Скачайте архив npm из GitHub Releases. [Документация](https://github.com/Onmaynec/Edge-Atlas/blob/main/docs/ru/INTEGRATION.md).
