#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host-side negative-path tests for the local M2181 handoff workaround.

Apply patches 0001, 0002 and 0003 first, then run:
  python3 tools/test_m2181_boot_display_handoff.py --kernel-source sources/linux-6.18

Compile the actual helper and mapper bodies with small host stubs. This
checks guard and mapping semantics, not real IOMMU hardware or cache behavior.
"""
import argparse
from pathlib import Path
import subprocess
import tempfile


STUBS = r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint64_t u64;
typedef uint64_t phys_addr_t;
struct device { void *of_node; };
struct device_node { int unused; };
struct iommu_domain { int unused; };
struct resource { u64 start, end; };
struct reserved_mem { u64 base, size; };
static struct device_node node;
static struct resource region;
static struct reserved_mem reservation;
static bool board, mdss, present, available, reusable, have_reservation;
static int address_error, map_error, map_calls, node_puts, translations;
static int mapping;
#define PAGE_SIZE 4096
#define IOMMU_READ 1
#define IOMMU_WRITE 2
#define IOMMU_NOEXEC 8
#define GFP_KERNEL 0
#define dev_info(...) ((void)0)
static u64 resource_size(const struct resource *r) { return r->end-r->start+1; }
static bool of_machine_is_compatible(const char *s) {
 assert(!strcmp(s,"meizu,m2181")); return board;
}
static bool of_device_is_compatible(void *np, const char *s) {
 (void)np; assert(!strcmp(s,"qcom,sm8350-mdss")); return mdss;
}
static struct device_node *of_find_node_by_path(const char *s) {
 assert(!strcmp(s,"/reserved-memory/stock-reserved@e9600000"));
 return present ? &node : NULL;
}
static struct reserved_mem *of_reserved_mem_lookup(struct device_node *np) {
 assert(np==&node); return have_reservation ? &reservation : NULL;
}
static int of_address_to_resource(struct device_node *np, int idx, struct resource *r) {
 assert(np==&node && idx==0); *r=region; return address_error;
}
static bool of_device_is_available(struct device_node *np) {
 assert(np==&node); return available;
}
static bool of_property_read_bool(struct device_node *np,const char *s) {
 assert(np==&node && !strcmp(s,"reusable")); return reusable;
}
static void of_node_put(struct device_node *np) { assert(np==&node); node_puts++; }
static phys_addr_t iommu_iova_to_phys(struct iommu_domain *d,u64 addr) {
 (void)d; translations++;
 if (mapping==1) return addr;
 if (mapping==2) return addr+PAGE_SIZE;
 if (mapping==3 && addr==region.start) return addr;
 return 0;
}
static int iommu_map(struct iommu_domain *d,u64 iova,u64 pa,u64 size,int prot,int gfp) {
 (void)d; assert(iova==region.start && pa==region.start);
 assert(size==0x2300000ULL && prot==(IOMMU_READ|IOMMU_NOEXEC));
 assert(!(prot&IOMMU_WRITE) && gfp==GFP_KERNEL); map_calls++; return map_error;
}
static void reset(void) {
 board=mdss=present=available=have_reservation=true; reusable=false;
 address_error=map_error=map_calls=node_puts=translations=mapping=0;
 region=(struct resource){0xe9600000ULL,0xeb8fffffULL};
 reservation=(struct reserved_mem){0xe9600000ULL,0x2300000ULL};
}
'''

CASES = r'''
int main(void) {
 struct device dev={0}; struct iommu_domain domain={0}; struct resource r;
 reset(); board=false;
 assert(arm_smmu_map_m2181_boot_display(&domain,&dev)==0 && !map_calls && !node_puts);
 reset(); mdss=false;
 assert(arm_smmu_map_m2181_boot_display(&domain,&dev)==0 && !translations);
 reset(); present=false;
 assert(arm_smmu_map_m2181_boot_display(&domain,&dev)==-ENODEV && !map_calls);
 reset(); available=false;
 assert(m2181_boot_display_region(&dev,&r)==-EINVAL && node_puts==1);
 reset(); reusable=true;
 assert(m2181_boot_display_region(&dev,&r)==-EINVAL && node_puts==1);
 reset(); have_reservation=false;
 assert(m2181_boot_display_region(&dev,&r)==-EINVAL && node_puts==1);
 reset(); reservation.base+=PAGE_SIZE;
 assert(m2181_boot_display_region(&dev,&r)==-EINVAL && node_puts==1);
 reset(); reservation.size-=PAGE_SIZE;
 assert(m2181_boot_display_region(&dev,&r)==-EINVAL && node_puts==1);
 reset(); region.start+=PAGE_SIZE;
 assert(m2181_boot_display_region(&dev,&r)==-EINVAL && node_puts==1);
 reset(); region.end-=PAGE_SIZE;
 assert(m2181_boot_display_region(&dev,&r)==-EINVAL && node_puts==1);
 reset(); address_error=-EIO;
 assert(m2181_boot_display_region(&dev,&r)==-EIO && node_puts==1);
 reset(); assert(m2181_boot_display_region(&dev,&r)==1 && node_puts==1);
 reset(); assert(arm_smmu_map_m2181_boot_display(&domain,&dev)==0);
 assert(map_calls==1 && translations==0x2300000/PAGE_SIZE && node_puts==1);
 reset(); mapping=1;
 assert(arm_smmu_map_m2181_boot_display(&domain,&dev)==0 && !map_calls);
 reset(); mapping=2;
 assert(arm_smmu_map_m2181_boot_display(&domain,&dev)==-EEXIST && !map_calls);
 reset(); mapping=3;
 assert(arm_smmu_map_m2181_boot_display(&domain,&dev)==-EEXIST && !map_calls);
 reset(); map_error=-ENOMEM;
 assert(arm_smmu_map_m2181_boot_display(&domain,&dev)==-ENOMEM && map_calls==1);
 printf("17 host-stub guard/map cases passed\n");
 return 0;
}
'''


def function(text, start, end):
    begin = text.index(start)
    return text[begin:text.index(end, begin)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel-source', type=Path, required=True)
    parser.add_argument('--cc', default='clang')
    parser.add_argument('--temp-dir', type=Path)
    args = parser.parse_args()
    source = args.kernel_source
    header = (source / 'include/soc/qcom/m2181-boot-display.h').read_text()
    smmu = (source / 'drivers/iommu/arm/arm-smmu/arm-smmu.c').read_text()
    kms = (source / 'drivers/gpu/drm/msm/msm_kms.c').read_text()
    helper = function(header, 'static inline int m2181_boot_display_region', '\n#endif')
    mapper = function(smmu, 'static int arm_smmu_map_m2181_boot_display', '\nstatic int arm_smmu_attach_dev')
    attach = function(smmu, 'static int arm_smmu_attach_dev(', '\nstatic int arm_smmu_attach_dev_type')
    assert attach.index('arm_smmu_init_domain_context') < attach.index('arm_smmu_map_m2181_boot_display')
    assert attach.index('arm_smmu_map_m2181_boot_display') < attach.index('arm_smmu_master_install_s2crs')
    vm = function(kms, 'struct drm_gpuvm *msm_kms_init_vm(', '\nvoid msm_drm_kms_unregister')
    assert 'va_end = boot_display.start;' in vm
    assert '0x1000, va_end - 0x1000, true' in vm
    with tempfile.TemporaryDirectory(prefix='m2181-boot-dma-test-', dir=args.temp_dir) as temp:
        cfile = Path(temp, 'test.c')
        executable = Path(temp, 'test')
        cfile.write_text(STUBS + helper + mapper + CASES)
        subprocess.run([args.cc, '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                        str(cfile), '-o', str(executable)], check=True)
        subprocess.run([str(executable)], check=True)
    print('Attach ordering and GEM IOVA exclusion checks passed')


if __name__ == '__main__':
    main()
