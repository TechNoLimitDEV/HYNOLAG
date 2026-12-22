using System;
using System.IO;
using System.Diagnostics;
using System.Text.RegularExpressions;
using System.Windows.Forms;

class Bootstrap {
    static int RunVersion(string root,string pointer,bool test) {
        string v=File.ReadAllText(Path.Combine(root,pointer)).Trim();
        if (!Regex.IsMatch(v,@"\A[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}\z"))
            throw new InvalidDataException("Invalid version");
        string folder=Path.Combine(root,"app-"+v);
#if CONSOLE
        string file=Path.Combine(folder,"HYNOLAG-CLI.exe");
#else
        string file=Path.Combine(folder,"HYNOLAG-Client.exe");
#endif
        var start=new ProcessStartInfo(file,test?"--smoke":""){WorkingDirectory=folder,UseShellExecute=false};
        using(var proc=Process.Start(start)){
#if CONSOLE
            if(!test){proc.WaitForExit();return proc.ExitCode;}
#else
            if(!test)return 0;
#endif
            if(!proc.WaitForExit(55000)){proc.Kill();return 5;}
            return proc.ExitCode;
        }
    }

    [STAThread]
    static int Main(string[] args) {
        string root=AppDomain.CurrentDomain.BaseDirectory;
        bool test=args.Length==1 && args[0]=="--smoke";
        try {return RunVersion(root,"current.txt",test);}
        catch(Exception) {
            if(test)return 1;
            try {return RunVersion(root,"previous.txt",false);}
            catch(Exception) {
                bool ru=false;
                try {ru=File.ReadAllText(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"HYNOLAG","language.txt")).Trim()=="ru";} catch(Exception){}
                MessageBox.Show(ru?"Не удалось запустить HYNOLAG. Переустанови его из официального релиза.":"Cannot start HYNOLAG. Reinstall from the official release.","HYNOLAG");
                return 1;
            }
        }
    }
}
