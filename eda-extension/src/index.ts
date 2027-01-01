/** PCB 顶栏入口。仅查询当前文档，所有内容由用户自行复制。 */
type Primitive = {
    getState_PrimitiveId?: () => string;
    getState_Designator?: () => string;
    primitiveId?: string;
    designator?: string;
};

type Board = {
    project: string;
    projectId: string;
    name: string;
    uuid: string;
    tab: string;
};

function notify(text: string): void {
    eda.sys_Message.showToastMessage(text);
}

async function currentBoard(): Promise<Board | undefined> {
    const doc = await eda.dmt_SelectControl.getCurrentDocumentInfo();
    if (!doc || doc.documentType !== 3 || !doc.uuid || !doc.tabId) {
        notify('请先打开工程中的 PCB 标签页。');
        return;
    }
    const project = await eda.dmt_Project.getCurrentProjectInfo();
    if (!project?.uuid || project.uuid !== doc.parentProjectUuid) {
        notify('无法确认当前工程，请在 PCB 标签页重试。');
        return;
    }
    const boards = await eda.dmt_Pcb.getAllPcbsInfo();
    const board = boards.find(item => item.uuid === doc.uuid);
    if (!board?.name) {
        notify('当前 PCB 缺少可核对的板名。');
        return;
    }
    return {
        project: project.friendlyName || project.name || '未命名工程',
        projectId: project.uuid,
        name: board.name,
        uuid: doc.uuid,
        tab: doc.tabId,
    };
}

function primitiveId(item: Primitive): string {
    return item.getState_PrimitiveId?.() || item.primitiveId || '';
}

async function readSelection() {
    const board = await currentBoard();
    if (!board) return;

    const control = eda.pcb_SelectControl;
    const selected: Primitive[] = control.getAllSelectedPrimitives
        ? await control.getAllSelectedPrimitives()
        : await control.getSelectedPrimitives();
    const ids = new Set(selected.map(primitiveId).filter(Boolean));
    const components = await eda.pcb_PrimitiveComponent.getAll();
    const refs = new Set<string>();
    for (const part of components) {
        if (!ids.has(part.getState_PrimitiveId())) continue;
        const ref = part.getState_Designator()?.trim();
        if (ref && /^[A-Za-z0-9][A-Za-z0-9_.+-]{0,39}$/.test(ref)) {
            refs.add(ref);
        }
    }
    const after = await currentBoard();
    if (!after || after.uuid !== board.uuid || after.tab !== board.tab ||
        after.projectId !== board.projectId || after.name !== board.name) {
        notify('当前板件已变化，请重新选择。');
        return;
    }
    return { board, refs: Array.from(refs).sort(), count: components.length };
}

export async function checkBoard(): Promise<void> {
    try {
        const data = await readSelection();
        if (!data) return;
        const { project, name } = data.board;
        notify(`${project} · ${name} · 共 ${data.count} 个器件，选中 ${data.refs.length} 个有效位号。`);
    } catch {
        notify('读取板件失败，请核对专业版版本及 PCB 状态。');
    }
}

export async function copySelection(): Promise<void> {
    try {
        const data = await readSelection();
        if (!data) return;
        if (!data.refs.length) {
            notify('请选中有位号的器件本体，走线和独立焊盘不计入。');
            return;
        }
        const payload = JSON.stringify({ board: data.board.name, refs: data.refs });
        if (!eda.sys_Dialog?.showInputDialog) {
            notify('当前版本缺少复制对话框，请升级专业版。');
            return;
        }
        await eda.sys_Dialog.showInputDialog(
            '在输入框中按 Ctrl+A、Ctrl+C，再粘贴至工作台的补充资料。',
            '关闭窗口不会写入工程。',
            'ForgeLab · 复制选中器件',
            'text',
            payload,
        );
    } catch {
        notify('未能读取选区，请重新选择器件。');
    }
}

export function showHelp(): void {
    eda.sys_Dialog.showInformationMessage(
        '用 ForgeLab-Next.cmd 打开工作台，在同名 PCB 上核对位号。' +
        '可将选区文本粘贴为补充资料。MCP 客户端可在仓库根目录启动 python -m src.mcp_server。' +
        '本扩展不会启动工作台或发送资料。',
        'ForgeLab · 工作台与 MCP',
    );
}
