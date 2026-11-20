import React,{useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Tabs,TabsList,TabsTrigger,TabsContent} from '@vendor/tabs';
import {Card,CardHeader,CardTitle,CardDescription,CardContent,CardFooter} from '@vendor/card';
import {Accordion,AccordionItem,AccordionTrigger,AccordionContent} from '@vendor/accordion';
import {Button} from '@vendor/button';
import {Badge} from '@vendor/badge';
import {Table,TableHeader,TableRow,TableHead,TableBody,TableCell} from '@vendor/table';
import papers from './papers.json';
import fullCards from './full-cards.json';
declare global {interface Window {PAPER_IMAGES:Record<string,string>;PAPER_FIGURE_URLS:Record<string,string>}}

const glossary=[['VLA / VLM','VLA 读图像与指令并输出机器人动作；VLM 是视觉语言模型，提供场景和语言表征。'],['WAM','世界—动作模型：联合建模未来视觉与动作，利用世界变化帮助控制。'],['DiT','扩散 Transformer：这里承担动作生成，把场景特征和机器人状态转成连续动作。'],['MoE','混合专家：模型拥有许多专家模块，每个 token 只调用一部分，总参数量与实际计算量应分开看。'],['DAgger','在策略自己访问到的状态上收集专家纠正，并把数据加入训练，减少执行时偏离演示分布的问题。'],['flow matching','训练模型逐步把噪声变成动作或视频；本文中的“损失”衡量生成过程与训练目标的差距。'],['action chunk','动作块：一次预测连续多个控制步骤，之后再观察和重新规划。'],['零样本','不再为目标任务额外训练；不表示模型从未接受任何机器人训练。'],['百分点','87.8% − 79.4%＝8.4 个百分点；相对提升则约为 10.6%。']];
const terms=[['TTT / 快权重','test-time training；执行中更新的记忆参数','TTT、fast weights','与慢权重微调分开'],['动作来源','provenance，标注动作由谁产生','source、provenance','不替换成动作质量'],['完整成功率','任务全部完成的比例','success rate、binary completion','与部分进度分开'],['归一化进度','按论文标准计分的部分完成程度','PS、task completion score','各论文评分口径独立'],['MoE / 总参数量','全部专家的参数规模','MoE、552B','与激活参数、可训练参数分开']];
function Paper({p}:{p:typeof papers[number]}){
 const full=fullCards[p.id as keyof typeof fullCards];
 return <Card className="paper"><CardHeader><CardDescription>{p.tag} · {p.version}</CardDescription><CardTitle><h1>{p.name}</h1></CardTitle><p className="subtitle">{p.title}</p><p className="claim">{p.claim}</p></CardHeader><CardContent>
 <section className="typeset"><h2>为什么需要它</h2><p>{p.problem}</p><p>{p.example}</p></section>
 <section className="typeset"><h2>方法怎么起作用</h2><ol className="method">{p.method.map(([h,t])=><li key={h}><h3>{h}</h3><p>{t}</p></li>)}</ol></section>
 <section className="method-figure"><h2>方法流程图</h2><figure><a href={window.PAPER_FIGURE_URLS[p.id]} target="_blank" rel="noreferrer"><img src={window.PAPER_IMAGES[p.id]} alt={p.name+' 方法流程图：'+p.figure}/></a><figcaption>{p.figure}</figcaption></figure><p className="note">论文原图 · 完整保留 · 点击放大</p></section>
 <section className="evidence" data-columns={p.headers.length}><h2>实验支持到哪里</h2><Table><TableHeader><TableRow>{p.headers.map(h=><TableHead key={h}>{h}</TableHead>)}</TableRow></TableHeader><TableBody>{p.rows.map((r,i)=><TableRow key={i}>{r.map((c,j)=><TableCell key={j}>{c}</TableCell>)}</TableRow>)}</TableBody></Table><p className="note">{p.evidence}</p></section>
 <section className="meaning typeset"><h2>贡献理解与评测边界</h2><p>{p.takeaway}</p><p className="limit">{p.limits}</p><p className="note">以上为阅读分析；作者明确承认的局限单列在精读记录第 12 节。</p></section>
 <Accordion type="multiple" className="extras"><AccordionItem value="full-card"><AccordionTrigger>完整精读记录 · 16 节</AccordionTrigger><AccordionContent><p className="note skill-note">nature-paper-card · {full.primary}{full.secondary!=='None'?' / '+full.secondary:''} · 依据全文与图表编号定位。论文陈述、阅读分析、待验证想法分别标注。</p><Accordion type="multiple" className="deep-sections">{full.sections.map(s=><AccordionItem key={s.number} value={s.number}><AccordionTrigger>{s.number} {s.title}</AccordionTrigger><AccordionContent><div className="deep-body typeset" dangerouslySetInnerHTML={{__html:s.html}}/></AccordionContent></AccordionItem>)}</Accordion></AccordionContent></AccordionItem></Accordion>
 </CardContent><CardFooter><div><p className="source-location">原文定位：{p.sections}</p><nav aria-label={p.name+'来源'}><a href={'https://arxiv.org/html/'+p.id+p.version.split(' · ')[0]} target="_blank" rel="noreferrer">论文全文</a><a href={'https://arxiv.org/abs/'+p.id} target="_blank" rel="noreferrer">摘要与版本</a><a href={'https://www.alphaxiv.org/abs/'+p.id} target="_blank" rel="noreferrer">alphaXiv</a>{p.project&&<a href={p.project} target="_blank" rel="noreferrer">项目</a>}</nav></div></CardFooter></Card>
}
function App(){
 const[selected,setSelected]=useState(papers[0].id);
 return <main><p className="intro">{papers.length} 篇论文 · 机制、场景、证据与边界</p><Tabs value={selected} onValueChange={setSelected} className="reader"><TabsList className="paper-picker" aria-label="选择论文">{papers.map((p,i)=><TabsTrigger key={p.id} value={p.id} className={'paper-tab tone-'+i}><span>{p.name}</span><small>{p.short}</small></TabsTrigger>)}</TabsList>{papers.map(p=><TabsContent key={p.id} value={p.id}><Paper p={p}/></TabsContent>)}</Tabs>
 <Accordion type="multiple" className="library-extras"><AccordionItem value="compare"><AccordionTrigger>论文对照：经验最终进入哪里？</AccordionTrigger><AccordionContent><div className="matrix"><Table><TableHeader><TableRow><TableHead>论文</TableHead><TableHead>更新方式</TableHead><TableHead>留下什么</TableHead></TableRow></TableHeader><TableBody>{papers.map(p=><TableRow key={p.id}><TableCell><Button variant="link" onClick={()=>{setSelected(p.id);window.scrollTo({top:0,behavior:'instant'})}}>{p.name}</Button></TableCell><TableCell>{p.update}</TableCell><TableCell>{p.asset}</TableCell></TableRow>)}</TableBody></Table></div><p className="note">这是根据论文机制整理的阅读分类。各篇的任务、数据和评测指标不同，成功率不构成跨论文排行榜。</p></AccordionContent></AccordionItem><AccordionItem value="glossary"><AccordionTrigger>术语速查与统一用法</AccordionTrigger><AccordionContent><div className="deep-table"><Table><TableHeader><TableRow>{["统一写法","定义","原文变体","本次采用"].map(x=><TableHead key={x}>{x}</TableHead>)}</TableRow></TableHeader><TableBody>{terms.map(row=><TableRow key={row[0]}>{row.map((x,i)=><TableCell key={i}>{x}</TableCell>)}</TableRow>)}</TableBody></Table></div><dl>{glossary.map(([term,definition])=><React.Fragment key={term}><dt>{term}</dt><dd>{definition}</dd></React.Fragment>)}</dl></AccordionContent></AccordionItem><AccordionItem value="sources"><AccordionTrigger>来源与阅读口径</AccordionTrigger><AccordionContent><p>技术解释与数字依据已导入论文原文，数字附近注明表格或章节。场景取自论文；“怎么理解”是基于这些证据的阅读归纳。</p><p>参考你给出的 alphaXiv、arxivdaily 与 awesome-RSI 的论文入口和卡片组织；卡片额外解释了机制、比较条件和结论边界。文案来源与调用记录保存在项目 responses 目录。</p></AccordionContent></AccordionItem></Accordion>
 </main>
}
createRoot(document.getElementById('root')!).render(<App/>);
