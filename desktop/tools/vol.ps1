Add-Type -TypeDefinition @'
using System;using System.Runtime.InteropServices;
[Guid("5CDF2C82-841E-4546-9722-0CF74078229A"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IVol{int a();int b();int c();int d();int SetMasterVolumeLevelScalar(float f,Guid g);int e();int GetMasterVolumeLevelScalar(out float f);int g1();int g2();int g3();int g4();int SetMute(bool m,Guid g);int GetMute(out bool m);}
[Guid("D666063F-1587-4E43-81F1-B948E807363F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IDev{int Activate(ref Guid id,int ctx,IntPtr p,[MarshalAs(UnmanagedType.IUnknown)]out object o);}
[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
public interface IEnum{int f();int GetDefaultAudioEndpoint(int flow,int role,out IDev d);}
[ComImport,Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")]public class MMEnum{}
public class V{public static string G(int flow,int role){var e=(IEnum)(object)new MMEnum();IDev d;e.GetDefaultAudioEndpoint(flow,role,out d);var id=typeof(IVol).GUID;object o;d.Activate(ref id,23,IntPtr.Zero,out o);var v=(IVol)o;float f;bool m;v.GetMasterVolumeLevelScalar(out f);v.GetMute(out m);return "volume "+f+" muted "+m;}}
'@
"speaker: " + [V]::G(0,0)
"microphone: " + [V]::G(1,0)
"microphone (calls): " + [V]::G(1,2)
