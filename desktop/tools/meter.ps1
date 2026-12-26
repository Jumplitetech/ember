# What the default speaker of Windows really receives: its peak, 20 times a second. meter.ps1 SECONDS
param([double]$seconds=10)
Add-Type -TypeDefinition @'
using System;using System.Runtime.InteropServices;
[Guid("C02216F6-8C67-4B5B-9D00-D008E73E0064"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IMeter{int GetPeakValue(out float p);}
[Guid("D666063F-1587-4E43-81F1-B948E807363F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IDev{int Activate(ref Guid id,int ctx,IntPtr p,[MarshalAs(UnmanagedType.IUnknown)]out object o);}
[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IEnum{int f();int GetDefaultAudioEndpoint(int flow,int role,out IDev d);}
[ComImport,Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")]public class MMEnum{}
public class M{static IMeter m;public static float P(){if(m==null){var e=(IEnum)(object)new MMEnum();IDev d;e.GetDefaultAudioEndpoint(0,0,out d);var id=typeof(IMeter).GUID;object o;d.Activate(ref id,23,IntPtr.Zero,out o);m=(IMeter)o;}float p;m.GetPeakValue(out p);return p;}}
'@
$null=[M]::P(); "ready"; [Console]::Out.Flush()
$end=(Get-Date).AddSeconds($seconds); while((Get-Date) -lt $end){ "{0:HH:mm:ss.f} {1:F4}" -f (Get-Date),[M]::P(); Start-Sleep -Milliseconds 45 }
