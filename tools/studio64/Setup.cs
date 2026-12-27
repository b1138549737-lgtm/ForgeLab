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
        string target = Path.Combine(parent, "ForgeLab-0.3.0-preview67B");
        try {
            if (!test) {
                if (Directory.Exists(target)) throw new IOException("该预览版已安装，请先核对现有安装目录。");
                if (MessageBox.Show("为当前用户安装 ForgeLab 0.3.0 预览版？\n\n"+target+"\n保留已有工作区和凭据。需要 Windows WebView2。", "ForgeLab", MessageBoxButtons.OKCancel) != DialogResult.OK) return 0;
            }
            Directory.CreateDirectory(work);
            string root = Path.GetFullPath(work)+Path.DirectorySeparatorChar;
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("studio67B.zip"))
            using (var zip = new ZipArchive(stream, ZipArchiveMode.Read)) {
                foreach(var file in zip.Entries) {
                    string path=Path.GetFullPath(Path.Combine(root,file.FullName));
                    if (!path.StartsWith(root,StringComparison.OrdinalIgnoreCase)) throw new IOException();
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    if(file.Name.Length>0) file.ExtractToFile(path);
                }
            }
            if (!File.Exists(Path.Combine(work,"ForgeLab.exe")) ||
                !File.Exists(Path.Combine(work,@"_internal\src\ui\guide64.html"))) throw new IOException();
            if(test) return 0;
            Directory.Move(work,target);
            string exe = Path.Combine(target,"ForgeLab.exe");
            string menu = Environment.GetFolderPath(Environment.SpecialFolder.Programs);
            var link = Path.Combine(menu,"ForgeLab 0.3.0 Preview 67B.lnk");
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