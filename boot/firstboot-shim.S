/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * ARM64 raw-Image entry shim for a boot.img-only hardware experiment.
 * ABL receives an ordinary ARM64 Image and retains its stock DTB handling.
 * Immediately before Linux entry, replace x0 with our embedded native DTB.
 * The inner kernel forces its own built-in RAM-only initramfs/cmdline.
 *
 * Build defines INNER_IMAGE, INNER_DTB, INNER_RUNTIME_BYTES as absolute
 * paths / the verified ARM64 Image header's runtime memory requirement.
 * Normal mode has no firmware calls, MMIO, storage access or EL transition.
 * The optional entry-only diagnostic issues PSCI SYSTEM_OFF instead of
 * entering Linux; no MMIO, storage access or EL transition in either mode.
 */

	.section .text, "ax"
	.balign 8
	.global _start
_start:
	/* MZ-compatible harmless instruction, then branch over Image header. */
	.inst 0x91005a4d
	b shim_entry
	.quad 0x80000
	.quad image_end - _start
	.quad 0x0a
	.quad 0
	.quad 0
	.quad 0
	.word 0x644d5241
	.word 0

shim_entry:
#ifdef M2181_SHIM_POWEROFF_PROBE
	/* Entry-only diagnostic. PSCI 1.0 / smc is in the captured stock DT.
	 * Match the nine-instruction footprint of the normal entry exactly.
	 * This does not enter Linux. An unexpected return only waits.
	 */
	mov w0, #8
	movk w0, #0x8400, lsl #16
	mov x1, xzr
	mov x2, xzr
	mov x3, xzr
	smc #0
1:
	wfe
	b 1b
	nop
#else
	adr x9, _start
	ldr x10, inner_offset
	add x10, x9, x10
	ldr x0, dtb_offset
	add x0, x9, x0
	mov x1, xzr
	mov x2, xzr
	mov x3, xzr
	br x10
#endif
	.balign 8
inner_offset:
	.quad inner_kernel - _start
dtb_offset:
	.quad inner_dtb - _start

	/* Optional offset is conditional on a separately verified loader base.
	 * Default preserves all earlier experiments' layout.
	 */
#ifdef INNER_IMAGE_OFFSET
	.org INNER_IMAGE_OFFSET, 0
#else
	.balign 0x200000
#endif
inner_kernel:
	.incbin INNER_IMAGE
	/* Do not put the DTB in memory the inner kernel will clear as BSS. */
	.space INNER_RUNTIME_BYTES - (. - inner_kernel), 0
	.balign 4096
inner_dtb:
	.incbin INNER_DTB
	.balign 4096
image_end:
