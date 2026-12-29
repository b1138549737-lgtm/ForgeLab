using System;
using System.IO;
using System.IO.Compression;
using System.Windows.Forms;
using System.Reflection;
using System.Diagnostics;
using System.Text;

class Setup {
    [STAThread]
    static int Main(string[] args) {
        bool test = args.Length == 1 && args[0] == "--verify";
        string parent = test ? Path.GetTempPath() : Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs");
        string work = Path.Combine(parent, "ForgeLab-preview-" + Guid.NewGuid().ToString("N"));
        string target = Path.Combine(parent, "ForgeLab-0.3.0-preview101");
        try {
            if (!test) {
                if (Directory.Exists(target)) {
                    MessageBox.Show("已存在此版本的安装目录，未覆盖原文件。\n\n"+target+"\n\n可从开始菜单打开此版本，或使用免安装版。", "ForgeLab");
                    return 1;
                }
                if (MessageBox.Show("为当前用户安装 ForgeLab 0.3.0 预览版 101？\n\n"+target+"\n保留已有工作区和凭据。需要 Windows WebView2。", "ForgeLab", MessageBoxButtons.OKCancel) != DialogResult.OK) return 0;
            }
            Directory.CreateDirectory(work);
            string root = Path.GetFullPath(work)+Path.DirectorySeparatorChar;
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("studio101.zip"))
            using (var zip = new ZipArchive(stream, ZipArchiveMode.Read)) {
                foreach(var file in zip.Entries) {
                    string path=Path.GetFullPath(Path.Combine(root,file.FullName));
                    if (!path.StartsWith(root,StringComparison.OrdinalIgnoreCase)) throw new IOException();
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    if(file.Name.Length>0) file.ExtractToFile(path);
                }
            }
            foreach (var required in new [] {
                "ForgeLab.exe", @"_internal\src\ui\guide64.html", @"_internal\src\ui\home64.html", @"_internal\src\ui\local85.html",
                @"_internal\src\ui\workflow101.js", @"_internal\src\ui\ledger61.js",
                @"_internal\src\ui\stages66.js", @"_internal\src\ui\walk88.js",
                @"_internal\src\ui\workshop.html", @"_internal\src\ui\project_space.js",
                @"_internal\src\ui\theme66.css", @"_internal\src\ui\cad67\occt-import-js.wasm",
                @"_internal\src\ui\components64.NOTICE", @"ThirdParty\Python-LICENSE.txt"
            }) {
                var info = new FileInfo(Path.Combine(work,required));
                if(!info.Exists || info.Length == 0) throw new IOException("缺少必要的程序文件，安装已取消。");
            }
            if(test) return 0;
            Directory.Move(work,target);
            string exe = Path.Combine(target,"ForgeLab.exe");
            string menu = Environment.GetFolderPath(Environment.SpecialFolder.Programs);
            var link = Path.Combine(menu,"ForgeLab 0.3.0 Preview 101.lnk");
            if(!File.Exists(link)){
                dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                dynamic shortcut=shell.CreateShortcut(link);
                shortcut.TargetPath=exe;
                shortcut.WorkingDirectory=target;
                shortcut.Save();
            }
            if(MessageBox.Show("已安装到 "+target+"\n现在启动吗？", "ForgeLab", MessageBoxButtons.YesNo)==DialogResult.Yes)
                Process.Start(exe);
            return 0;
        } catch(Exception ex) {
            if(!test) MessageBox.Show(ex.Message+"\n"+target,"ForgeLab");
            return 1;
        } finally {
            if (test && Directory.Exists(work) && Path.GetDirectoryName(Path.GetFullPath(work)) == parent.TrimEnd(Path.DirectorySeparatorChar))
                Directory.Delete(work,true);
        }
    }
}