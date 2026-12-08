plugins { `kotlin-dsl` }

repositories { mavenCentral() }

dependencies { testImplementation("junit:junit:4.13.2") }

tasks.test {
    systemProperty("tamaweb.index", rootDir.parentFile.resolve("Tamaweb/index.html").absolutePath)
}
