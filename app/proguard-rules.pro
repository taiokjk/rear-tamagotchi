# R8 strips the reflectively-constructed Shizuku user service otherwise, and
# the failure is a runtime InstantiationException that will not show up in a
# debug build.
-keep class lamginx.reartama.rear.RearUserService { *; }
-keep interface lamginx.reartama.IRearService { *; }
-keep class lamginx.reartama.IRearService$Stub { *; }
-keep interface lamginx.reartama.IRearMirror { *; }
-keep class lamginx.reartama.IRearMirror$Stub { *; }
-keep interface lamginx.reartama.ICameraListener { *; }
-keep class lamginx.reartama.ICameraListener$Stub { *; }
