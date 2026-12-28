import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@vendor/tabs';
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from '@vendor/card';
import { Accordion, AccordionItem, AccordionTrigger, AccordionContent } from '@vendor/accordion';
import { Button } from '@vendor/button';
import { Badge } from '@vendor/badge';
import { Table, TableHeader, TableRow, TableHead, TableBody, TableCell } from '@vendor/table';
import papers from './papers.json';
import fullCards from './full-cards.json';
import emphasis from './emphasis.json';
import { figureUrl, paperUrl } from './paper-links.mjs';
declare global {
  interface Window {
    PAPER_IMAGES: Record<string, string>;
    PAPER_FIGURE_URLS: Record<string, string>;
  }
}

const glossary = [
  ['VLA / VLM', 'VLA 读图像与指令并输出机器人动作；VLM 是视觉语言模型，提供场景和语言表征。'],
  ['WAM', '世界—动作模型：联合建模未来视觉与动作，利用世界变化帮助控制。'],
  ['DiT', '扩散 Transformer：这里承担动作生成，把场景特征和机器人状态转成连续动作。'],
  ['MoE', '混合专家：模型拥有许多专家模块，每个 token 只调用一部分，总参数量与实际计算量应分开看。'],
  ['DAgger', '在策略自己访问到的状态上收集专家纠正，并把数据加入训练，减少执行时偏离演示分布的问题。'],
  ['flow matching', '训练模型逐步把噪声变成动作或视频；本文中的“损失”衡量生成过程与训练目标的差距。'],
  ['action chunk', '动作块：一次预测连续多个控制步骤，之后再观察和重新规划。'],
  ['零样本', '不再为目标任务额外训练；不表示模型从未接受任何机器人训练。'],
  ['百分点', '87.8% − 79.4%＝8.4 个百分点；相对提升则约为 10.6%。'],
];
const terms = [
  ['TTT / 快权重', 'test-time training；执行中更新的记忆参数', 'TTT、fast weights', '与慢权重微调分开'],
  ['动作来源', 'provenance，标注动作由谁产生', 'source、provenance', '不替换成动作质量'],
  ['完整成功率', '任务全部完成的比例', 'success rate、binary completion', '与部分进度分开'],
  ['归一化进度', '按论文标准计分的部分完成程度', 'PS、task completion score', '各论文评分口径独立'],
  ['MoE / 总参数量', '全部专家的参数规模', 'MoE、552B', '与激活参数、可训练参数分开'],
];
function KeyPhrases({ text, phrases = [] }: { text: string; phrases?: string[] }) {
  const matches: { start: number; end: number }[] = [];
  for (const phrase of phrases) {
    const start = text.indexOf(phrase);
    if (start >= 0 && !matches.some((m) => start < m.end && start + phrase.length > m.start))
      matches.push({ start, end: start + phrase.length });
  }
  matches.sort((a, b) => a.start - b.start);
  let cursor = 0;
  const parts: React.ReactNode[] = [];
  for (const m of matches) {
    parts.push(text.slice(cursor, m.start));
    parts.push(
      <strong className="key-phrase" key={m.start}>
        {text.slice(m.start, m.end)}
      </strong>,
    );
    cursor = m.end;
  }
  parts.push(text.slice(cursor));
  return <>{parts}</>;
}
function ReadingNumbers({ text }: { text: string }) {
  let count = 0;
  return (
    <>
      {text.split(/(\d+(?:\.\d+)?(?:[%％]|\s*\/\s*\d+|K\b|B\b))/g).map((part, i) =>
        i % 2 === 1 && count++ < 5 ? (
          <span className="reading-number" key={i}>
            {part}
          </span>
        ) : (
          part
        ),
      )}
    </>
  );
}
function topic(tag: string) {
  return tag.includes('部署')
    ? 'insight'
    : tag.includes('数据')
      ? 'interpretation'
      : tag.includes('评测')
        ? 'evidence'
        : 'model';
}
function cellRole(header: string, name: string) {
  return /不能|限制|边界/.test(header)
    ? 'boundary'
    : header.includes(name) || /^(本方法结果|结果|后训练后)$/.test(header)
      ? 'result'
      : 'neutral';
}
function sectionTone(number: string) {
  return ['02', '06', '07', '08'].includes(number)
    ? 'insight'
    : number === '10'
      ? 'evidence'
      : ['12', '13', '16'].includes(number)
        ? 'boundary'
        : ['11', '14', '15'].includes(number)
          ? 'interpretation'
          : 'neutral';
}
function MethodFigure({ p }: { p: (typeof papers)[number] }) {
  const image = window.PAPER_IMAGES[p.id];
  const source = window.PAPER_FIGURE_URLS[p.id];
  const [zoom, setZoom] = useState<string>();
  React.useEffect(() => {
    const url = figureUrl(image);
    setZoom(url);
    return () => URL.revokeObjectURL(url);
  }, [image]);
  return (
    <section className="method-figure">
      <h2>方法流程图</h2>
      <figure>
        <a href={zoom} aria-label={p.name + ' · 放大方法原图'} target="_blank" rel="noreferrer">
          <img src={image} alt={p.name + ' 方法流程图：' + p.figure} />
        </a>
        <figcaption>{p.figure}</figcaption>
      </figure>
      {/^https?:\/\//i.test(source) && (
        <p className="note">
          <a href={source} target="_blank" rel="noreferrer">
            原图来源
          </a>
        </p>
      )}
    </section>
  );
}
function Paper({ p }: { p: (typeof papers)[number] }) {
  const full = fullCards[p.id as keyof typeof fullCards];
  const focus =
    (p as typeof p & { emphasis?: { method?: string[][]; takeaway?: string[] } }).emphasis ??
    emphasis[p.id as keyof typeof emphasis];
  return (
    <Card className="paper">
      <CardHeader>
        <CardDescription className="paper-meta">
          <Badge variant="outline" data-topic={topic(p.tag)}>
            {p.tag}
          </Badge>
          <span>{p.version}</span>
        </CardDescription>
        <CardTitle>
          <h1>{p.name}</h1>
        </CardTitle>
        <p className="subtitle">{p.title}</p>
        <div className="lead-panel" data-reading-tone="insight">
          <span className="reading-label">核心结论</span>
          <p className="claim">
            <ReadingNumbers text={p.claim} />
          </p>
        </div>
      </CardHeader>
      <CardContent>
        <section className="typeset problem-section">
          <h2>为什么需要它</h2>
          <p>{p.problem}</p>
          <div className="scenario">
            <span className="reading-label">论文场景</span>
            <p>{p.example}</p>
          </div>
        </section>
        <section className="typeset method-section" data-reading-tone="insight">
          <h2>方法怎么起作用</h2>
          <ol className="method">
            {p.method.map(([h, t], i) => (
              <li key={h}>
                <h3>{h}</h3>
                <p>
                  <KeyPhrases text={t} phrases={focus?.method?.[i]} />
                </p>
              </li>
            ))}
          </ol>
        </section>
        <MethodFigure p={p} />
        <section className="evidence" data-reading-tone="evidence" data-columns={p.headers.length}>
          <h2>实验支持到哪里</h2>
          <Table aria-label={p.name + ' · 实验对照'}>
            <TableHeader>
              <TableRow>
                {p.headers.map((h, i) => (
                  <TableHead key={i} scope="col" data-cell-role={cellRole(h, p.name)}>
                    {h}
                  </TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {p.rows.map((r, i) => (
                <TableRow key={i}>
                  {r.map((c, j) => (
                    <TableCell key={j} data-cell-role={cellRole(p.headers[j], p.name)}>
                      {cellRole(p.headers[j], p.name) === 'result' ? <ReadingNumbers text={c} /> : c}
                    </TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <p className="note">{p.evidence}</p>
        </section>
        <section className="meaning typeset">
          <div className="takeaway-panel" data-reading-tone="interpretation">
            <h2>贡献理解</h2>
            <p>
              <KeyPhrases text={p.takeaway} phrases={focus?.takeaway} />
            </p>
          </div>
          <div className="boundary-panel" data-reading-tone="boundary">
            <h2>评测边界</h2>
            <p className="limit">{p.limits}</p>
          </div>
          <p className="note">阅读分析 · 作者自述局限见第 12 节。</p>
        </section>
        <Accordion type="multiple" className="extras">
          <AccordionItem value="full-card">
            <AccordionTrigger>完整精读记录 · 16 节</AccordionTrigger>
            <AccordionContent>
              <p className="note skill-note">
                nature-paper-card · {full.primary}
                {full.secondary !== 'None' ? ' / ' + full.secondary : ''}
              </p>
              <Accordion type="multiple" className="deep-sections">
                {full.sections.map((s) => (
                  <AccordionItem
                    key={s.number}
                    value={s.number}
                    data-reading-tone={sectionTone(s.number)}
                  >
                    <AccordionTrigger>
                      <span className="section-number">{s.number}</span>{' '}
                      <span className="section-heading">{s.title}</span>
                    </AccordionTrigger>
                    <AccordionContent>
                      <div className="deep-body typeset" dangerouslySetInnerHTML={{ __html: s.html }} />
                    </AccordionContent>
                  </AccordionItem>
                ))}
              </Accordion>
            </AccordionContent>
          </AccordionItem>
        </Accordion>
      </CardContent>
      <CardFooter>
        <div>
          <p className="source-location">原文定位：{p.sections}</p>
          <nav aria-label={p.name + '来源'}>
            <a href={paperUrl(p.id, p.version)} target="_blank" rel="noreferrer">
              论文全文
            </a>
            <a href={'https://arxiv.org/abs/' + p.id} target="_blank" rel="noreferrer">
              摘要与版本
            </a>
            <a href={'https://www.alphaxiv.org/abs/' + p.id} target="_blank" rel="noreferrer">
              alphaXiv
            </a>
            {p.project && (
              <a href={p.project} target="_blank" rel="noreferrer">
                项目
              </a>
            )}
          </nav>
        </div>
      </CardFooter>
    </Card>
  );
}
function App() {
  const [selected, setSelected] = useState(papers[0].id);
  const tabs = React.useRef<Record<string, HTMLButtonElement | null>>({});
  function selectFromComparison(id: string) {
    setSelected(id);
    const tab = tabs.current[id];
    tab?.focus({ preventScroll: true });
    tab?.scrollIntoView({ block: 'start' });
  }
  return (
    <main>
      <p className="intro">论文精读 · {papers.length} 篇</p>
      <Tabs value={selected} onValueChange={setSelected} className="reader">
        <TabsList className="paper-picker" aria-label="选择论文">
          {papers.map((p) => (
            <TabsTrigger
              key={p.id}
              ref={(node) => {
                tabs.current[p.id] = node;
              }}
              value={p.id}
              data-topic={topic(p.tag)}
              className="paper-tab"
            >
              <span>{p.name}</span>
              <small>{p.short}</small>
            </TabsTrigger>
          ))}
        </TabsList>
        {papers.map((p) => (
          <TabsContent key={p.id} value={p.id}>
            <Paper p={p} />
          </TabsContent>
        ))}
      </Tabs>
      <Accordion type="multiple" className="library-extras">
        <AccordionItem value="compare">
          <AccordionTrigger>论文对照</AccordionTrigger>
          <AccordionContent>
            <div className="matrix">
              <Table aria-label="论文对照">
                <TableHeader>
                  <TableRow>
                    <TableHead scope="col">论文</TableHead>
                    <TableHead scope="col">更新方式</TableHead>
                    <TableHead scope="col">留下什么</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {papers.map((p) => (
                    <TableRow key={p.id}>
                      <TableCell>
                        <Button variant="link" onClick={() => selectFromComparison(p.id)}>
                          {p.name}
                        </Button>
                      </TableCell>
                      <TableCell>{p.update}</TableCell>
                      <TableCell>{p.asset}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
            <p className="note">任务和评测口径各异，成功率不可直接比较。</p>
          </AccordionContent>
        </AccordionItem>
        <AccordionItem value="glossary">
          <AccordionTrigger>机器人学习术语</AccordionTrigger>
          <AccordionContent>
            <div className="deep-table">
              <Table aria-label="机器人学习术语">
                <TableHeader>
                  <TableRow>
                    {['统一写法', '定义', '原文变体', '本次采用'].map((x) => (
                      <TableHead key={x} scope="col">
                        {x}
                      </TableHead>
                    ))}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {terms.map((row) => (
                    <TableRow key={row[0]}>
                      {row.map((x, i) => (
                        <TableCell key={i}>{x}</TableCell>
                      ))}
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
            <dl>
              {glossary.map(([term, definition]) => (
                <React.Fragment key={term}>
                  <dt>{term}</dt>
                  <dd>{definition}</dd>
                </React.Fragment>
              ))}
            </dl>
          </AccordionContent>
        </AccordionItem>
        <AccordionItem value="sources">
          <AccordionTrigger>来源与阅读口径</AccordionTrigger>
          <AccordionContent>
            <ul className="source-list">
              {papers.map((p) => (
                <li key={p.id}>
                  <a href={paperUrl(p.id, p.version)} target="_blank" rel="noreferrer">
                    {p.name}
                  </a>{' '}
                  · {p.id} · {p.version}
                  <p className="note">{p.sections}</p>
                </li>
              ))}
            </ul>
            <p className="note">文案来源记录 · provenance.json</p>
          </AccordionContent>
        </AccordionItem>
      </Accordion>
    </main>
  );
}
createRoot(document.getElementById('root')!).render(<App />);
