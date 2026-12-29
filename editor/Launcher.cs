using System;
using System.IO;
using System.Diagnostics;
using System.Windows.Forms;
class Launcher {
 [STAThread] static void Main() {
  try {
   var dir=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"editor");
   var py=Path.Combine(AppDomain.CurrentDomain.BaseDirectory, @".venv\Scripts\pythonw.exe");
   if(!File.Exists(Path.Combine(dir,"start.pyw"))) throw new Exception("Keep Flatlock.exe beside the editor folder.");
   var p=new ProcessStartInfo(py,"-B start.pyw");
   p.UseShellExecute=false;
   p.WorkingDirectory=dir;
   Process.Start(p);
  } catch(Exception e) {MessageBox.Show(e.Message,"Flatlock");}
 }
}
