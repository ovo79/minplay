using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

class VideoLiteLauncher
{
    static void Main(string[] args)
    {
        string here = AppDomain.CurrentDomain.BaseDirectory;
        string srcDir = Path.Combine(here, "src");
        string mainPy = Path.Combine(srcDir, "main.py");
        string pythonw = @"C:\Users\36206\.dsh\bili-duty\.venv\Scripts\pythonw.exe";

        if (!File.Exists(pythonw))
        {
            MessageBox.Show("找不到 pythonw.exe：\n" + pythonw, "VideoLite", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }
        if (!File.Exists(mainPy))
        {
            MessageBox.Show("找不到 main.py：\n" + mainPy, "VideoLite", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }

        string arg = "";
        if (args.Length > 0)
        {
            arg = "\"" + args[0] + "\"";
        }

        try
        {
            ProcessStartInfo psi = new ProcessStartInfo();
            psi.FileName = pythonw;
            psi.Arguments = "\"" + mainPy + "\" " + arg;
            psi.UseShellExecute = false;
            psi.WorkingDirectory = srcDir;
            Process.Start(psi);
        }
        catch (Exception ex)
        {
            MessageBox.Show("启动失败：\n" + ex.Message, "VideoLite", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
