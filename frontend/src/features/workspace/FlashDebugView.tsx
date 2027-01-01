import { Cable, ShieldCheck } from 'lucide-react'
import { Card } from '../../components/ui/Card'
import { Badge } from '../../components/ui/Badge'
export function FlashDebugView() {
  return (
    <div className="enter grid gap-4">
      <Card>
        <h2 className="flex items-center gap-2">
          <ShieldCheck size={20} />
          固件防错版核对
        </h2>
        <div className="flex items-center gap-2 my-5">
          <span className="size-3 rounded-full bg-error opacity-20" />
          <span className="size-3 rounded-full bg-warning" />
          <span className="size-3 rounded-full bg-success opacity-20" />
          <Badge tone="warn">尚未核对</Badge>
        </div>
        <p className="text-secondary">阶段 4 将接入校验引擎，对照构建清单核对固件版本。</p>
      </Card>
      <Card>
        <h2 className="flex items-center gap-2">
          <Cable size={20} />
          ESP 串口烧录台
        </h2>
        <div className="flex flex-wrap gap-3 my-5">
          <select disabled aria-label="串口" className="border rounded-xl p-3 flex-1 bg-subtle">
            <option>串口未连接</option>
          </select>
          <button disabled className="bg-subtle rounded-xl px-5">
            开始烧录
          </button>
        </div>
        <p className="text-secondary">阶段 4 开放串口连接与调试。</p>
      </Card>
    </div>
  )
}
