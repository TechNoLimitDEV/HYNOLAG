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
        string file=Path.Combine(folder,"HYNOLAG-Client.exe");
        var start=new ProcessStartInfo(file,test?"--smoke":""){WorkingDirectory=folder,UseShellExecute=false};
        using(var proc=Process.Start(start)){
            if(!test)return 0;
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
                MessageBox.Show("Не удалось запустить HYNOLAG. Переустанови его из официального релиза.","HYNOLAG");
                return 1;
            }
        }
    }
}
