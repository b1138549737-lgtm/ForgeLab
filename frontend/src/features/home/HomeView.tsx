import { ready, request } from '../../api/bridge'
import { useState } from 'react'
import {
  ArrowRight,
  CircuitBoard,
  FolderOpen,
  Link2,
  Search,
  Sparkles,
  Plug,
  Star,
  FolderKanban,
  Clock3,
  Trash2,
} from 'lucide-react'
import { useApp, update } from '../../stores/useAppStore'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Card } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
import { Modal } from '../../components/ui/Modal'
import type { ProjectSummary } from '../../types/forgelab'
import { Cover } from './Cover'
export function HomeView() {
  const { items, remove, refresh, enter, loading, demo, startOnboarding, star, open } = useApp()
  const [url, setUrl] = useState('')
  const [fetching, setFetching] = useState(false)
  const [error, setError] = useState('')
  async function analyze() {
    if (loading || fetching || !url.trim()) return
    setFetching(true)
    setError('')
    update({ loading: true })
    try {
      const api = await ready
      const result = await request(api.import_public_url(url.trim()), 30000)
      if (!result.project) throw Error('未获取项目资料，请检查公开链接。')
      await refresh().catch(() => update({ notice: '已导入，项目列表刷新失败' }))
      enter(result.project)
    } catch (e) {
      setError(e instanceof Error ? e.message : '抓取失败，请稍后重试')
    } finally {
      setFetching(false)
      update({ loading: false })
    }
  }
  const [deleting, confirm] = useState<ProjectSummary>()
  const [query, search] = useState(''),
    [only, filter] = useState(false)
  const list = items.filter(
    (p) => (!only || p.star) && p.title.toLowerCase().includes(query.toLowerCase().trim()),
  )
  return (
    <div className="enter h-full overflow-auto">
      {deleting && <Modal title="删除本地项目" close={() => confirm(undefined)}>
        <p>确定删除「{deleting.title}」？删除后无法恢复。</p>
        <div className="flex justify-end gap-2 mt-5">
          <Button onClick={() => confirm(undefined)}>取消</Button>
          <Button className="bg-danger text-error hover:bg-danger" onClick={() => {
            void remove(deleting.key)
            confirm(undefined)
          }}>确认删除</Button>
        </div>
      </Modal>}
      <main className="mx-auto max-w-[1190px] px-[5%] pb-10">
        <section className="hero text-center py-[clamp(44px,8vh,100px)]">
          <Badge>
            <Sparkles size={14} />
            AI 硬件复刻工作台
          </Badge>
          <h1 className="text-[clamp(26px,3.5vw,44px)] font-bold tracking-tight mt-4 mb-7">
            今天想复刻哪块板子<span className="text-active">？</span>
          </h1>
          <form
            className="flex items-center mx-auto max-w-[700px] rounded-2xl shadow-lift border bg-surface p-2 pl-5 focus-within:border-brand"
            onSubmit={(e) => {
              e.preventDefault()
              void analyze()
            }}
          >
            <Link2 className="text-muted" size={21} />
            <Input
              value={url} disabled={fetching} onChange={e => { setUrl(e.target.value); setError('') }}
              placeholder="粘贴立创开源项目链接"
              className="flex-1 border-none text-base bg-transparent focus-visible:outline-none"
            />
            <Button type="submit" disabled={loading || !url.trim()} variant="primary" className="h-11 px-5">
              {fetching ? '正在抓取公开页…' : '开始分析'} <ArrowRight size={17} />
            </Button>
          </form>
          {error && <p role="alert" className="mt-3 text-sm text-error">{error}</p>}
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <Button
              variant="outline"
              className="rounded-full text-xs"
              disabled={loading} onClick={() => update({ importing: 'scan' })}
            >
              <CircuitBoard size={16} className="text-ember" />
              读取已打开的嘉立创 EDA
            </Button>
            <Button
              variant="outline"
              className="rounded-full text-xs"
              disabled={loading} onClick={() => update({ importing: 'local' })}
            >
              <FolderOpen size={16} />
              导入本地 BOM / 工程
            </Button>
            <Button variant="outline" className="rounded-full text-xs" onClick={()=>update({settings:'mcp'})}>
              <Plug size={16} className="text-active"/>MCP 工具生态
            </Button>
          </div>
        </section>
        <div className="flex items-center gap-3 flex-wrap mb-5">
          <h2 className="text-xl">我的项目</h2>
          <span className="mr-auto text-xs text-muted">
            {demo ? '演示 · ' : ''}
            {items.length}
          </span>
          <label className="relative">
            <Search size={16} className="absolute top-2.5 left-3 text-muted" />
            <Input
              type="search"
              placeholder="搜索项目"
              className="pl-9 w-44"
              value={query}
              onChange={(e) => search(e.target.value)}
            />
          </label>
          <div className="flex rounded-xl bg-subtle p-1">
            {['全部', '已收藏'].map((t, i) => (
              <Button
                key={t}
                aria-pressed={only === !!i}
                className={
                  only === !!i
                    ? 'h-7 text-xs bg-surface shadow-card hover:bg-surface'
                    : 'h-7 text-xs'
                }
                onClick={() => filter(!!i)}
              >
                {t}
              </Button>
            ))}
          </div>
        </div>
        {list.length ? (
          <div className="grid sm:grid-cols-2 min-[900px]:grid-cols-3 gap-5">
            {list.map((p) => (
              <Card
                key={p.key}
                className="relative p-0 overflow-hidden hover:-translate-y-1 hover:shadow-lift hover:border-strong"
              >
                <div className="dots h-44 bg-subtle">
                  <Cover url={p.cover} />
                </div>
                <div className="absolute left-3 top-3">
                  <Badge tone={p.status_tone === 'info' ? 'active' : p.status_tone}>
                    <span className="size-1.5 rounded-full bg-current" />
                    {p.status_badge || '待补充资料'}
                  </Badge>
                </div>
                <div className="p-5 border-t">
                  <button
                    className="text-base font-semibold text-left after:absolute after:inset-0 hover:text-active"
                    onClick={() => open(p.key)}
                  >
                    {p.title}
                  </button>
                  <p className="mt-2 text-xs text-muted flex items-center gap-1.5">
                    <Clock3 size={13} />
                    更新于 {p.date || '未知'}
                  </p>
                </div>
                {p.deletable === true && <Button title="删除项目" disabled={loading}
                  className="absolute right-13 top-3 size-8 rounded-full bg-surface shadow-card hover:text-error"
                  onClick={() => confirm(p)}><Trash2 size={15} /></Button>}
                <Button
                  title={p.star ? '取消收藏' : '收藏'}
                  aria-pressed={p.star}
                  className="absolute right-3 top-3 bg-surface size-8 rounded-full shadow-card"
                  onClick={() => star(p.key)}
                >
                  <Star size={16} className={p.star ? 'text-copper fill-current' : ''} />
                </Button>
              </Card>
            ))}
          </div>
        ) : (
          <Card className="py-10 text-center space-y-4 text-secondary">
            <FolderKanban className="mx-auto" />
            <p>
              {loading
                ? '正在读取项目…'
                : items.length
                  ? '没有匹配的项目'
                  : '还没有项目，先试试工作台'}
            </p>
            {!loading &&
              (items.length ? (
                <Button
                  variant="outline"
                  onClick={() => {
                    search('')
                    filter(false)
                  }}
                >
                  显示全部项目
                </Button>
              ) : (
                <Button variant="active" disabled={loading} onClick={startOnboarding}>
                  打开官方教程板（新手引导）
                </Button>
              ))}
          </Card>
        )}
      </main>
    </div>
  )
}
