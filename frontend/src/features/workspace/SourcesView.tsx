import { Files, ArrowUpRight } from 'lucide-react'
import { useProject } from '../../stores/useAppStore'
import { Card } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
export function SourcesView() {
  const { project } = useProject()
  return (
    <Card className="enter">
      <h2 className="flex items-center gap-2">
        <Files size={18} />
        项目资料
      </h2>
      <div className="divide-y mt-4">
        {project.sources?.length ? (
          project.sources.map((s, i) => (
            <div key={i} className="py-4">
              <div className="flex gap-3 items-center">
                <Badge>
                  {
                    {
                      author_note: '作者说明',
                      attachment: '附件',
                      link: '链接',
                      eda: 'EDA 记录',
                    }[s.kind]
                  }
                </Badge>
                <b>{s.title}</b>
                {s.url && /^https?:\/\//i.test(s.url) && (
                  <a
                    className="ml-auto text-active flex"
                    href={s.url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    打开
                    <ArrowUpRight size={16} />
                  </a>
                )}
              </div>
              <p className="mt-2 text-secondary whitespace-pre-wrap">{s.snippet || s.url}</p>
            </div>
          ))
        ) : (
          <p className="text-muted">暂时没有资料</p>
        )}
      </div>
    </Card>
  )
}
