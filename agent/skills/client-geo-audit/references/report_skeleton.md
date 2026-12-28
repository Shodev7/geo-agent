# Скелет отчёта: готовые куски разметки

Все классы уже в `assets/report.css`. Копировать и наполнять.

## Оценка
```html
<section class="score" id="score" aria-label="Оценка видимости для LLM">
  <div class="top">
    <div class="big">6<small> / 10</small></div>
    <div class="lbl">Видимость для LLM и цитируемость<span>Насколько ChatGPT, Perplexity и Gemini знают компанию и ссылаются на сайт. Замер ДД.ММ.ГГГГ</span></div>
  </div>
  <div class="scale">
    <div class="ticks"><i class="on"></i><i class="on"></i><i class="on"></i><i class="on"></i><i class="on"></i><i class="on"></i><i></i><i></i><i class="goal"></i><i></i></div>
    <div class="nums"><b>1</b><b>2</b><b>3</b><b>4</b><b>5</b><b>6</b><b>7</b><b>8</b><b>9</b><b>10</b></div>
    <div class="legend"><span><i style="background:var(--brass);border-color:var(--brass)"></i>сейчас: 6</span><span><i style="background:repeating-linear-gradient(45deg,var(--gulf-soft),var(--gulf-soft) 4px,var(--paper) 4px,var(--paper) 8px);border-color:var(--gulf)"></i>цель к дню 90: 9</span></div>
  </div>
  <p style="max-width:none;margin:14px 0 0">Один абзац-вердикт с цифрами. Четыре составляющие, каждая до 2.5:</p>
  <div class="parts">
    <div class="part"><div class="pn"><b>1.5</b> / 2.5</div><div class="pt">Технический доступ и разметка</div><div class="pd">…</div><div class="bar2"><i style="width:60%"></i></div></div>
    <!-- ещё три -->
  </div>
</section>
```
`.ticks i.on` - закрашенные деления по текущей оценке, `i.goal` - штриховка на целевом.

## Главный вывод
```html
<section class="keyfind" aria-label="Главный вывод">
  <div class="eyebrow">Главный вывод</div>
  <h3>Одна мысль заголовком</h3>
  <p>Абзац. Ключевые слова через <strong>…</strong> - они подсвечиваются латунным.</p>
  <p>Второй абзац - вторая по важности находка.</p>
</section>
```

## Плитки и вердикт
```html
<div class="tiles">
  <div class="tile good"><div class="n">4.8</div><div class="l">подпись</div></div>
  <div class="tile warn">…</div><div class="tile crit">…</div>
</div>
<div class="verdict"><p><strong>Диагноз.</strong> …</p><p><strong>Главный рычаг.</strong> …</p></div>
```

## Таблица, пилюли, бары
```html
<div class="tbl"><table>
<tr><th>…</th></tr>
<tr class="me"><td>клиент - латунная подсветка строки</td><td class="num">123</td><td><span class="pill good">ок</span></td></tr>
</table></div>

<div class="bars">
  <div class="bar"><span>конкурент</span><div class="track"><div class="fill" style="width:69%"></div></div><span class="v">69</span></div>
  <div class="bar me"><span>клиент</span><div class="track"><div class="fill" style="width:41%"></div></div><span class="v">41</span></div>
</div>
```

## Сегменты ЦА
```html
<div class="seg">
  <div class="card"><h4>1. Название сегмента</h4><p class="k">маркер · канал · чек</p><p>Ситуация, что ищет, чек, что главное.</p></div>
</div>
```

## Две колонки (отстройка)
```html
<div class="two">
  <div><h3>Что уже есть</h3><ul>…</ul></div>
  <div><h3>Рекомендуемая отстройка</h3><ol>…</ol></div>
</div>
```

## Закрытые фиксы
```html
<div class="fixhead">
  <div class="eyebrow">Что с этим делать</div>
  <h2>Фиксы: 10 пунктов, которые закрывают разрыв</h2>
  <div class="stages">
    <div class="stage"><div class="st">Этап 1 · фундамент</div><div class="chips"><span class="chip">01</span><span class="chip">02</span><span class="chip">03</span><span class="chip">04</span></div><div class="ph"><i style="width:62%"></i><i style="width:48%"></i><i style="width:71%"></i><i style="width:40%"></i></div></div>
    <div class="stage"><div class="st">Этап 2 · контент</div><div class="chips"><span class="chip">05</span><span class="chip">06</span><span class="chip">07</span></div><div class="ph"><i style="width:55%"></i><i style="width:66%"></i><i style="width:44%"></i></div></div>
    <div class="stage"><div class="st">Этап 3 · масштаб</div><div class="chips"><span class="chip">08</span><span class="chip">09</span><span class="chip">10</span></div><div class="ph"><i style="width:58%"></i><i style="width:37%"></i><i style="width:69%"></i></div></div>
    <div class="lock"><span>Готовые рекомендации - передаются на старте работ</span></div>
    <div class="stage-note">10 пунктов внедрения, каждый закрывает конкретную дыру из аудита. Готовые рекомендации, ТЗ, тексты страниц и шаблоны разметки передаются на старте работ.</div>
  </div>
  <div class="cta"><p><strong>Внедрение за 90 дней</strong></p><p>Цель к дню 90: …</p></div>
</div>
```

## Закрытый шаблон кода
```html
<div class="locked"><pre>{
  "@context": "https://schema.org",
  "@type": "Тип",
  "xxxxxxxxxx": "xxxxxxxxxxxxxxxxxxxxxxxxxxx",
  …14 строк заглушки…
}</pre><div class="lock"><span>Готовый шаблон - передаётся на старте работ</span></div></div>
```

## Закрытый список правок сайта
```html
<h2 id="site">Сайт и SEO: что чинить</h2>
<p>N пунктов технических правок сайта: … Детальный список с приоритетами и инструкциями для разработчика подготовлен.</p>
<div class="locked site-locked"><ul><li><strong>xxxxxxx.</strong> xxxx xxxxx…</li>…</ul><div class="lock"><span>Черновик готов - передаётся на старте работ</span></div></div>
```

## План и KPI
```html
<div class="plan">
  <div class="col"><h4>Дни 1-30: …</h4><ol>…</ol></div>
  <div class="col"><h4>Дни 31-60: …</h4><ol>…</ol></div>
  <div class="col"><h4>Дни 61-90: …</h4><ol>…</ol></div>
</div>
<h3>KPI к дню 90</h3>
<div class="tbl"><table><tr><th>Метрика</th><th>Сейчас</th><th>Цель</th></tr>…</table></div>
```
