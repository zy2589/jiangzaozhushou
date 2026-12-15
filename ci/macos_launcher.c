#include <mach-o/dyld.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    char raw[PATH_MAX], executable[PATH_MAX], resources[PATH_MAX];
    uint32_t length = sizeof(raw);
    if (_NSGetExecutablePath(raw, &length) != 0 || realpath(raw, executable) == NULL) {
        perror("Cannot locate application");
        return 1;
    }
    char *slash = strrchr(executable, '/');
    if (slash == NULL) return 1;
    *slash = '\0';
    int size = snprintf(resources, sizeof(resources), "%s/../Resources", executable);
    if (size < 0 || (size_t)size >= sizeof(resources) || chdir(resources) != 0) {
        perror("Cannot open application resources");
        return 1;
    }
    char **arguments = calloc((size_t)argc + 4, sizeof(char *));
    if (arguments == NULL) return 1;
    arguments[0] = "./python/bin/python3";
    arguments[1] = "-EsB";
    arguments[2] = "./launch_assistant.pyw";
    for (int i = 1; i < argc; ++i) arguments[i + 2] = argv[i];
    execv(arguments[0], arguments);
    perror("Cannot start bundled Python");
    free(arguments);
    return 1;
}
