using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Reflection;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Windows.Media.Imaging;
using System.Threading.Tasks;
using Forms = System.Windows.Forms;

class Setup {
    static Stream Resource(string name) {
        return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
    }
    static string Destination(string folder) {
        string path = Path.Combine(folder, "HYNOLAG");
        for (int i=2; Directory.Exists(path) || File.Exists(path); i++)
            path = Path.Combine(folder, "HYNOLAG-" + i);
        return path;
    }
    static void Extract(string target, IProgress<int> progress) {
        if (Directory.Exists(target) || File.Exists(target))
            throw new IOException("Папка уже занята. Выбери другое место.");
        string staging = target + ".install-" + Guid.NewGuid().ToString("N");
        Directory.CreateDirectory(staging);
        try {
            using (var zip = new ZipArchive(Resource("payload.zip"), ZipArchiveMode.Read)) {
                int count=0;
                foreach (var entry in zip.Entries) {
                    string path = Path.GetFullPath(Path.Combine(staging,entry.FullName));
                    if (!path.StartsWith(staging + Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Недопустимый путь в архиве.");
                    if (entry.Name.Length == 0) continue;
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    entry.ExtractToFile(path, false);
                    if(progress!=null) progress.Report(++count*100/zip.Entries.Count);
                }
            }
            if (!File.Exists(Path.Combine(staging,"HYNOLAG.exe"))) throw new InvalidDataException();
            Directory.Move(staging,target);
        } finally {
            if (Directory.Exists(staging)) Directory.Delete(staging,true);
        }
    }
    static void Link(string folder) {
        dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
        string desktop=Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
        string file=Path.Combine(desktop,"HYNOLAG.lnk");
        for (int i=2;File.Exists(file);i++) file=Path.Combine(desktop,"HYNOLAG "+i+".lnk");
        dynamic link=shell.CreateShortcut(file);
        link.TargetPath=Path.Combine(folder,"HYNOLAG.exe");
        link.WorkingDirectory=folder;
        link.Save();
    }
    [STAThread]
    static int Main(string[] args) {
        try {
            return Start(args);
        } catch(Exception e) {
            if(args.Length>0) File.WriteAllText("smoke-error.log",e.ToString());
            else MessageBox.Show(e.ToString(),"HYNOLAG");
            return 1;
        }
    }
    static int Start(string[] args) {
        bool smoke=args.Length==1 && args[0]=="--smoke";
        try {
            var app=new Application();
            Window w;
            using (var input=Resource("Setup.xaml")) w=(Window)XamlReader.Load(input);
            var icon=new BitmapImage();
            icon.BeginInit(); icon.CacheOption=BitmapCacheOption.OnLoad;
            icon.StreamSource=Resource("icon.png");icon.EndInit();
            w.Icon=icon;
            ((Image)w.FindName("Logo")).Source=icon;
            var drives=(ComboBox)w.FindName("Drives");
            var browse=(Button)w.FindName("Browse");
            var install=(Button)w.FindName("Install");
            var target=(TextBlock)w.FindName("Target");
            var info=(TextBlock)w.FindName("Info");
            var check=(CheckBox)w.FindName("Shortcut");
            var progress=(ProgressBar)w.FindName("Progress");
            string local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string home=Path.Combine(local,"Programs");
            drives.SelectionChanged += delegate {
                var item=drives.SelectedItem as ComboBoxItem;
                if (item!=null) target.ToolTip=target.Text=Destination((string)item.Tag);
            };
            foreach (var d in DriveInfo.GetDrives()) {
                try {
                    if (!d.IsReady || (d.DriveType!=DriveType.Fixed && d.DriveType!=DriveType.Removable)) continue;
                    bool preferred=String.Equals(Path.GetPathRoot(local),d.Name,StringComparison.OrdinalIgnoreCase);
                    var item=new ComboBoxItem {Content=String.Format("{0}    {1:N1} ГБ свободно",d.Name,d.AvailableFreeSpace/1073741824d),
                      Tag=preferred?home:d.Name};
                    drives.Items.Add(item);
                    if (preferred) drives.SelectedItem=item;
                } catch (IOException) {}
            }
            if (drives.SelectedIndex<0) target.Text=Destination(home);
            browse.Click+=delegate {
                using (var dlg=new Forms.FolderBrowserDialog()) {
                    dlg.Description="В выбранной папке будет создан отдельный каталог HYNOLAG.";
                    if (dlg.ShowDialog()==Forms.DialogResult.OK) {
                        drives.SelectedIndex=-1;target.ToolTip=target.Text=Destination(dlg.SelectedPath);
                    }
                }
            };
            
            if (smoke) {
                if (Environment.GetEnvironmentVariable("HYNOLAG_CAPTURE_SETUP")=="1") {
                    w.Show();
                    w.UpdateLayout();
                    var visual=(FrameworkElement)w.Content;
                    var shot=new RenderTargetBitmap((int)visual.ActualWidth*2,(int)visual.ActualHeight*2,192,192,System.Windows.Media.PixelFormats.Pbgra32);
                    shot.Render(visual);
                    var png=new PngBitmapEncoder();
                    png.Frames.Add(BitmapFrame.Create(shot));
                    using (var output=File.Create("docs/setup.png")) png.Save(output);
                    w.Hide();
                }
                string dir=Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString("N"));
                try {
                    Extract(dir,null);
                    using(var proc=Process.Start(Path.Combine(dir,"HYNOLAG.exe"),"--smoke")){
                        if (!proc.WaitForExit(60000)) {proc.Kill();return 3;}
                        return proc.ExitCode;
                    }
                } finally {if(Directory.Exists(dir)) Directory.Delete(dir,true);}
            }
            bool busy=false;
            w.Closing+=(s,e)=>e.Cancel=busy;
            install.Click+=async delegate {
                if(busy)return;
                string dir=target.Text;
                busy=true;
                install.IsEnabled=browse.IsEnabled=drives.IsEnabled=check.IsEnabled=false;
                info.Text="Устанавливаю HYNOLAG…";
                try {
                    var report=new Progress<int>(v=>progress.Value=v);
                    await Task.Run(()=>Extract(dir,report));
                    if (check.IsChecked==true) {
                        try {Link(dir);} catch(Exception) {MessageBox.Show("Не удалось создать ярлык. Папка: "+dir);}
                    }
                    Process.Start(new ProcessStartInfo(Path.Combine(dir,"HYNOLAG.exe")){WorkingDirectory=dir});
                    busy=false;w.Close();
                } catch(Exception e) {
                    busy=false;
                    info.Text=e.Message;
                    install.IsEnabled=browse.IsEnabled=drives.IsEnabled=check.IsEnabled=true;
                }
            };
            return app.Run(w);
        } catch(Exception e) {
            if (smoke) File.WriteAllText("smoke-error.log",e.ToString());
            else MessageBox.Show(e.Message,"HYNOLAG");
            return 1;
        }
    }
}
