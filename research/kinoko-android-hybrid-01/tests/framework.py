"""Robolectric component tests, independent of Android emulators. Run from a trusted source tree."""
import hashlib, os, subprocess, zipfile, sys
from pathlib import Path
here=Path(__file__).resolve().parent
store=here.parent/'build'/'framework'
jars=store/'jars'
platforms=store/'platforms'
for p in jars,platforms:p.mkdir(exist_ok=True,parents=True)
cp=[]
for line in (here/'framework-deps.txt').read_text().splitlines():
    digest,url=line.split()
    name=url.split('/')[-1]
    platform=name.startswith('android-all-')
    target=(platforms if platform else jars)/name
    if not target.exists():
        if '--download' not in sys.argv:raise SystemExit('Missing test files. Use --download to fetch test dependencies.')
        subprocess.run(['curl','-fLsS','--retry','2',url,'-o',target],check=True)
    with target.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise ValueError(name)
    if target.suffix=='.aar':
        with zipfile.ZipFile(target) as z:
            target=target.with_suffix('.jar')
            target.write_bytes(z.read('classes.jar'))
    if not platform:cp.append(str(target))
jdk=os.environ['KOTLIN_HOME']
compiler=['java','-Xmx512m','-cp',str(Path(jdk)/'lib/*'),'org.jetbrains.kotlin.cli.jvm.K2JVMCompiler','-kotlin-home',jdk]
android=os.environ.get('PLATFORM_JAR') or Path(os.environ['ANDROID_HOME'])/'platforms/android-36/android.jar'
app=store/'main.jar'
tests=store/'tests.jar'
subprocess.run(compiler+['-cp',android,here.parent/'app/src/main/java','-d',app],check=True)
cp=os.pathsep.join(sorted(cp)+[str(app),str(Path(jdk)/'lib/kotlin-stdlib.jar'),str(next(platforms.glob('android-all-16-*.jar')))])
subprocess.run(compiler+['-cp',cp,here/'FrameworkTest.kt','-d',tests],check=True)
subprocess.run(['java','-Xmx768m','-Drobolectric.usePreinstrumentedJars=false','-Drobolectric.offline=true',
    '-Drobolectric.dependency.dir='+str(platforms),'-cp',str(tests)+os.pathsep+cp,
    'org.junit.runner.JUnitCore','jp.kinoko.hybrid.FrameworkTest'],check=True)
