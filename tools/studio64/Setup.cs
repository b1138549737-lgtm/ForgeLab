using System;
using System.IO;
using System.IO.Compression;
using System.Windows.Forms;
using System.Reflection;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Collections.Generic;

class Setup {
    const string Name = "ForgeLab __VERSION__ Preview __BUILD__";
    const string Folder = "ForgeLab-__VERSION__-preview__BUILD__";
    const string Receipt = ".forgelab-installed";
    const string Payload = "__ZIP_HASH__";
    static readonly StringComparison Paths = StringComparison.OrdinalIgnoreCase;

    static void Require(bool value, string message) {
        if (!value) throw new IOException(message);
    }
    static bool Plain(string path) {
        return (File.GetAttributes(path) & FileAttributes.ReparsePoint)==0;
    }
    static void DirectChild(string parent,string path) {
        Require(String.Equals(Path.GetDirectoryName(Path.GetFullPath(path)),
            Path.GetFullPath(parent).TrimEnd(Path.DirectorySeparatorChar),Paths),
            "安装路径不符合预期，已停止。");
    }
    static string Fresh(string parent) {
        // Keep paths below the .NET Framework limit, even with a redirected long TEMP.
        string path=Path.Combine(parent,"fl-"+Path.GetRandomFileName());
        DirectChild(parent,path);
        Require(!Directory.Exists(path)&&!File.Exists(path),"临时目录已存在。");
        return path;
    }
    // Only the installer creates these random staging directories. Never
    // recurse through a link or run cleanup on the installed application path.
    static void ClearScratch(string parent,string path) {
        if (!Directory.Exists(path)) return;
        DirectChild(parent,path);
        string leaf=Path.GetFileName(path);
        Require(System.Text.RegularExpressions.Regex.IsMatch(leaf,@"^fl-[a-z0-9]{8}\.[a-z0-9]{3}$"),
            "临时目录名称异常，已保留。");
        ClearContents(path);
    }
    static void ClearContents(string path) {
        Require(Plain(path),"检测到链接，已保留。");
        foreach(string file in Directory.GetFiles(path)) {
            Require(Plain(file),"检测到链接，已保留。");
            File.Delete(file);
        }
        foreach(string dir in Directory.GetDirectories(path)) ClearContents(dir);
        Directory.Delete(path);
    }
    static bool SameFile(string a,string b) {
        if (!File.Exists(b)||!Plain(a)||!Plain(b)) return false;
        using(var sha=SHA256.Create())
        using(var source=File.OpenRead(a))
        using(var target=File.OpenRead(b))
            return source.Length==target.Length &&
                System.Linq.Enumerable.SequenceEqual(sha.ComputeHash(source),sha.ComputeHash(target));
    }
    static bool SameTree(string source,string target) {
        if (!Directory.Exists(target)||!Plain(source)||!Plain(target)) return false;
        if(Directory.GetFileSystemEntries(source).Length!=Directory.GetFileSystemEntries(target).Length)return false;
        foreach(string dir in Directory.GetDirectories(source))
            if(!SameTree(dir,Path.Combine(target,Path.GetFileName(dir))))return false;
        foreach(string file in Directory.GetFiles(source))
            if(!SameFile(file,Path.Combine(target,Path.GetFileName(file))))return false;
        return true;
    }
    static void Extract(string work) {
        Require(!Directory.Exists(work)&&!File.Exists(work),"临时目录已占用。");
        Directory.CreateDirectory(work);
        string root=Path.GetFullPath(work)+Path.DirectorySeparatorChar;
        var seen=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("studio__BUILD__.zip")) {
            using(var sha=SHA256.Create()) {
                string hash=BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","");
                Require(String.Equals(hash,Payload,StringComparison.OrdinalIgnoreCase),"安装包内容校验失败。");
            }
            stream.Position=0;
            using(var zip=new ZipArchive(stream,ZipArchiveMode.Read)) {
                foreach(var entry in zip.Entries) {
                    string relative=entry.FullName.Replace('/','\\');
                    bool directory=relative.EndsWith("\\",StringComparison.Ordinal);
                    string path=Path.GetFullPath(Path.Combine(root,relative));
                    Require(!Path.IsPathRooted(relative)&&relative.IndexOf(':')<0&&
                        path.StartsWith(root,Paths)&&seen.Add(path.TrimEnd('\\')),"压缩包目录异常。");
                    foreach(string part in relative.TrimEnd('\\').Split('\\'))
                        Require(part.Length>0&&!part.EndsWith(".")&&!part.EndsWith(" "),"文件名异常。");
                    if(directory)Directory.CreateDirectory(path);
                    else {
                        Directory.CreateDirectory(Path.GetDirectoryName(path));
                        entry.ExtractToFile(path);
                    }
                }
            }
        }
        foreach(var required in new [] {
            "ForgeLab.exe", @"_internal\src\ui\guide64.html", @"_internal\src\ui\home64.html", @"_internal\src\ui\local85.html",
            @"_internal\src\ui\workflow101.js", @"_internal\src\ui\ledger61.js", @"_internal\src\ui\progress110.js",
            @"_internal\src\ui\stages66.js", @"_internal\src\ui\walk88.js", @"_internal\src\ui\frontend107.js",
            @"_internal\src\ui\workshop.html", @"_internal\src\ui\project_space.js", @"_internal\src\ui\frontend107.css",
            @"_internal\src\ui\theme66.css", @"_internal\src\ui\cad67\occt-import-js.wasm",
            @"_internal\src\ui\components64.NOTICE", @"ThirdParty\Python-LICENSE.txt", @"ThirdParty\frontend107.NOTICE",
            @"ThirdParty\ForgeLab-LICENSE.txt", @"_internal\src\ui\cad67\license.occt.txt",
            @"_internal\src\ui\cad67\license.occt-import-js.txt"
        }) {
            var info=new FileInfo(Path.Combine(work,required));
            Require(info.Exists&&info.Length>0,"缺少必要的程序文件，安装已取消。");
        }
        Require(File.ReadAllText(Path.Combine(work,@"_internal\VERSION")).Trim()=="__VERSION__" &&
                File.ReadAllText(Path.Combine(work,@"_internal\PREVIEW")).Trim()=="__BUILD__","版本标记不一致。");
        using(var stamp=new StreamWriter(new FileStream(Path.Combine(work,Receipt),FileMode.CreateNew)))
            stamp.WriteLine(Name+" "+Payload);
    }

    static bool Shortcut(string link,string target,bool create) {
        if (!create&&(!File.Exists(link)||!Plain(link)))return false;
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        try {
            dynamic shortcut=shell.CreateShortcut(link);
            try {
                string exe=Path.Combine(target,"ForgeLab.exe");
                if(create) {
                    shortcut.TargetPath=exe;
                    shortcut.WorkingDirectory=target;
                    shortcut.Description=Name;
                    shortcut.Save();
                }
                return String.Equals((string)shortcut.TargetPath,exe,Paths)&&
                       String.Equals((string)shortcut.WorkingDirectory,target,Paths)&&
                       String.Equals((string)shortcut.Description,Name,StringComparison.Ordinal)&&
                       String.IsNullOrEmpty((string)shortcut.Arguments);
            } finally {Marshal.FinalReleaseComObject(shortcut);}
        } finally {Marshal.FinalReleaseComObject(shell);}
    }
    static void CreateLink(string link,string target) {
        string staged=Path.Combine(Path.GetDirectoryName(link),Guid.NewGuid().ToString("N")+".lnk");
        Require(!File.Exists(staged),"快捷方式暂存冲突。");
        try {
            Require(Shortcut(staged,target,true)&&Shortcut(staged,target,false),"快捷方式校验失败。");
            File.Move(staged,link);
        } finally {if(File.Exists(staged)&&Plain(staged)) File.Delete(staged);}
    }
    static void Install(string work,string target,string link,Action<string,string> create) {
        bool existing=Directory.Exists(target);
        if(existing)Require(SameTree(work,target),"安装目录有差异或不是本安装器创建的。已保留全部内容。");
        if(File.Exists(link)) {
            Require(existing&&Shortcut(link,target,false),"快捷方式已被占用，未替换。");
            return;
        }
        if(!existing)Directory.Move(work,target);
        try {create(link,target);}
        catch {
            // Move back only a tree installed by this attempt, never a repair.
            if(!existing)Directory.Move(target,work);
            throw;
        }
    }
    static void CheckAvailable(string folder) {
        Require(Plain(folder),"检测到链接，已停止。");
        foreach(string dir in Directory.GetDirectories(folder))CheckAvailable(dir);
        foreach(string file in Directory.GetFiles(folder)) {
            Require(Plain(file)&&(File.GetAttributes(file)&FileAttributes.ReadOnly)==0,"文件受保护，请检查后重试。");
            using(File.Open(file,FileMode.Open,FileAccess.Read,FileShare.None)) {}
        }
    }
    // Limit removal to the exact files independently extracted from this build.
    // Refuse additional files, even if they only appeared during the operation.
    static void RemoveInstalled(string reference,string retired) {
        Require(Plain(retired),"目录内容已变化。");
        foreach(string dir in Directory.GetDirectories(reference))
            RemoveInstalled(dir,Path.Combine(retired,Path.GetFileName(dir)));
        foreach(string file in Directory.GetFiles(reference)) {
            string dest=Path.Combine(retired,Path.GetFileName(file));
            Require(SameFile(file,dest),"文件已变化，已停止。");
            File.Delete(dest);
        }
        Directory.Delete(retired,false);
    }
    static void Uninstall(string work,string target,string link) {
        Require(SameTree(work,target),"本版目录含额外或变更的文件，或缺少安装记录。未移除任何文件。");
        bool hasLink=File.Exists(link);
        if(hasLink)Require(Shortcut(link,target,false),"快捷方式已改变，未执行卸载。");
        CheckAvailable(target);
        string retired=Fresh(Path.GetDirectoryName(target));
        Directory.Move(target,retired);
        try {
            Require(SameTree(work,retired),"卸载前文件已变化，已停止。");
            if(hasLink)File.Delete(link);
        } catch {
            Directory.Move(retired,target);
            throw;
        }
        try {RemoveInstalled(work,retired);}
        catch {throw new IOException("已移出本版，剩余文件保留在 "+retired);}
    }
    static void ExpectRefusal(Action test) {
        try {test();}
        catch(IOException){return;}
        throw new IOException("应拒绝修改，实际未拒绝。");
    }
    // Exactly the production paths for install, repair and removal. Never touch
    // the user's menu, workspace, registry or installed versions in this mode.
    static void Lifecycle(string parent,string work,string target,string link) {
        string prior=Path.Combine(parent,"earlier-preview");
        Directory.CreateDirectory(prior);
        string old=Path.Combine(prior,"previous.txt");
        string data=Path.Combine(parent,"workspace-sentinel");
        File.WriteAllText(old,"previous");
        File.WriteAllText(data,"private");
        ExpectRefusal(delegate {
            Install(work,target,link,delegate(string a,string b){throw new IOException("simulated link failure");});
        });
        Require(Directory.Exists(work)&&!Directory.Exists(target)&&!File.Exists(link),"首次安装未回退。");
        File.WriteAllText(link,"foreign shortcut");
        ExpectRefusal(delegate {Install(work,target,link,CreateLink);});
        Require(File.ReadAllText(link)=="foreign shortcut"&&!Directory.Exists(target),"覆盖了既有快捷方式。");
        File.Delete(link);
        Install(work,target,link,CreateLink);
        Require(Shortcut(link,target,false)&&File.Exists(Path.Combine(target,Receipt)),"安装自检失败。");
        Extract(work);
        Install(work,target,link,CreateLink);
        File.Delete(link);
        Install(work,target,link,CreateLink);
        Require(Shortcut(link,target,false),"修复自检失败。");
        string personal=Path.Combine(target,"unmanaged.txt");
        File.WriteAllText(personal,"do not touch");
        ExpectRefusal(delegate {Install(work,target,link,CreateLink);});
        ExpectRefusal(delegate {Uninstall(work,target,link);});
        Require(File.ReadAllText(personal)=="do not touch","未保留额外文件。");
        File.Delete(personal);
        using(var held=File.Open(Path.Combine(target,"ForgeLab.exe"),FileMode.Open,FileAccess.Read,FileShare.Read))
            ExpectRefusal(delegate {Uninstall(work,target,link);});
        Require(SameTree(work,target)&&File.Exists(link),"应用使用中仍执行了卸载。");
        Uninstall(work,target,link);
        Require(!Directory.Exists(target)&&!File.Exists(link)&&File.ReadAllText(old)=="previous"&&
            File.ReadAllText(data)=="private","卸载、旧版或工作区边界错误。");
    }

    [STAThread]
    static int Main(string[] args) {
        string mode=args.Length==0?"":args[0];
        if(args.Length>1||(mode!=""&&mode!="--verify"&&mode!="--verify-lifecycle"&&mode!="--uninstall"))return 2;
        bool test=mode=="--verify"||mode=="--verify-lifecycle";
        bool remove=mode=="--uninstall";
        string temp=Path.GetTempPath();
        string parent=test?Fresh(temp):Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs");
        string menu=test?Path.Combine(parent,"menu"):Environment.GetFolderPath(Environment.SpecialFolder.Programs);
        string work=Fresh(parent),target=Path.Combine(parent,Folder),link=Path.Combine(menu,Name+".lnk");
        try {
            DirectChild(parent,target);
            DirectChild(menu,link);
            if (!test) {
                if(!remove&&Directory.Exists(target)){
                    DialogResult choice=MessageBox.Show("本版已安装。\n\n是　核对并修复本版快捷方式\n否　进入本版卸载确认\n取消　不作改动",
                        Name,MessageBoxButtons.YesNoCancel,MessageBoxIcon.Question,MessageBoxDefaultButton.Button3);
                    if(choice==DialogResult.Cancel)return 0;
                    remove=choice==DialogResult.No;
                }
                string prompt=remove?"请先退出本版 ForgeLab。\n只卸载本版程序及其快捷方式？旧版本、工作区与凭据保留。":
                    "为当前用户安装或修复此版本？\n保留旧版本、工作区和凭据。需要 Windows WebView2。";
                if(MessageBox.Show(prompt+"\n\n"+target,Name,MessageBoxButtons.OKCancel,
                    MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.OK)return 0;
            }
            Directory.CreateDirectory(parent);
            Require(Plain(parent),"安装位置含链接。");
            Extract(work);
            if(mode=="--verify")return 0;
            Directory.CreateDirectory(menu);
            Require(Plain(menu),"快捷方式位置含链接。");
            if(test){Lifecycle(parent,work,target,link);return 0;}
            if(remove) {
                Uninstall(work,target,link);
                MessageBox.Show("已卸载本版。已有旧版可从开始菜单打开。",Name);
            } else {
                Install(work,target,link,CreateLink);
                if(MessageBox.Show("已安装到 "+target+"\n现在启动吗？",Name,MessageBoxButtons.YesNo)==DialogResult.Yes)
                    Process.Start(Path.Combine(target,"ForgeLab.exe"));
            }
            return 0;
        } catch(Exception ex) {
            if(!test)MessageBox.Show((ex is PathTooLongException?
                "安装位置路径过长，请使用免安装 ZIP 并解压到较短的目录。":ex.Message)+"\n"+target,Name);
            else Console.Error.WriteLine(ex.GetType().Name+": "+ex.Message);
            return 1;
        } finally {
            if(test)ClearScratch(temp,parent);
            else ClearScratch(parent,work);
        }
    }
}
