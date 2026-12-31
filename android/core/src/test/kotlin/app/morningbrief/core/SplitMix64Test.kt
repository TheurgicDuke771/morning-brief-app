package app.morningbrief.core

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import java.io.File
import kotlin.test.Test
import kotlin.test.assertEquals

/** Runs the shared test cases in spec/fixtures/rng/ (feature F-001). */
class SplitMix64Test {
    private val fixtures = File(System.getProperty("fixtures.dir"))

    @Test
    fun matchesSharedCases() {
        val cases = Json.parseToJsonElement(fixtures.resolve("rng/splitmix64.json").readText()).jsonArray
        for (case in cases) {
            val c = case.jsonObject
            val input = c.getValue("input").jsonObject
            val rng = SplitMix64(input.getValue("seed").jsonPrimitive.content.toULong())
            val values = List(input.getValue("count").jsonPrimitive.int) { rng.next().toString() }
            val expected = c.getValue("expected").jsonObject.getValue("values").jsonArray.map { it.jsonPrimitive.content }
            assertEquals(expected, values, "case ${c.getValue("name").jsonPrimitive.content}")
        }
    }
}
